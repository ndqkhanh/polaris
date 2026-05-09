"""End-to-end experiment-lifecycle orchestrator (P2).

Wires the experiment tools, the lab notebook, the ClaimGate hook, and
a cross-family reviewer pair, then runs the agent loop end-to-end
against a scripted executor. Mirrors the shape of
:mod:`polaris_skills.workflows.lit_survey`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from polaris_core.hooks import HookRegistry
from polaris_core.loop import AgentLoop, LoopConfig, LoopOutcome
from polaris_core.models import CrossModelPair
from polaris_core.observability import CostLedger, HIREmitter
from polaris_core.permissions import PermissionBridge, PermissionMode
from polaris_core.tools import ToolRegistry

from ..builtin.experiment_lifecycle import tools as exp_tools
from ..builtin.experiment_lifecycle.tools import (
    AnalyseRunsTool,
    DesignExperimentTool,
    EmitExperimentClaimTool,
    ExperimentWorkspace,
    OpenRunTool,
    RecordMetricsTool,
)
from ..hooks_provenance import ProvenanceClaimGate


@dataclass
class ExperimentResult:
    """Summary returned by :func:`run`."""

    workspace: ExperimentWorkspace
    outcome: LoopOutcome
    run_ids: list[str] = field(default_factory=list)
    claim_ids: list[str] = field(default_factory=list)
    wiki_slugs: list[str] = field(default_factory=list)


def run(
    hypothesis: str,
    program_dir: Path | str,
    *,
    models: CrossModelPair,
    permission_mode: PermissionMode = PermissionMode.NORMAL,
    max_iterations: int = 24,
) -> ExperimentResult:
    """Run the experiment-lifecycle workflow end-to-end."""
    program_dir = Path(program_dir)
    workspace = ExperimentWorkspace.open(program_dir)
    workspace.ensure_program_node(title=f"Program: {hypothesis}")
    exp_tools.set_workspace(workspace)

    tools = ToolRegistry()
    for tool_cls in (
        DesignExperimentTool,
        OpenRunTool,
        RecordMetricsTool,
        AnalyseRunsTool,
        EmitExperimentClaimTool,
    ):
        tools.register(tool_cls())

    hooks = HookRegistry()
    hooks.register(ProvenanceClaimGate(workspace.ledger))

    emitter = HIREmitter(program_dir / ".polaris" / "events")
    cost = CostLedger(program_dir / ".polaris" / "events")
    bridge = PermissionBridge(mode=permission_mode)

    loop = AgentLoop(
        models,
        tools,
        emitter,
        cost,
        config=LoopConfig(
            max_iterations=max_iterations,
            require_reviewer=models.has_reviewer(),
        ),
        permission_bridge=bridge,
        hooks=hooks,
    )

    outcome = loop.run(
        [
            {
                "role": "system",
                "content": (
                    "You are running the experiment-lifecycle skill. "
                    "Drive the design → open_run → record_metrics → "
                    "analyse_runs → emit_experiment_claim sequence."
                ),
            },
            {"role": "user", "content": f"Hypothesis: {hypothesis}"},
        ]
    )

    return ExperimentResult(
        workspace=workspace,
        outcome=outcome,
        run_ids=[e.record.run_id for e in workspace.notebook.all()],
        claim_ids=[c.claim_id for c in workspace.ledger.all()],
        wiki_slugs=list(workspace.wiki.slugs()),
    )


__all__ = ["ExperimentResult", "run"]
