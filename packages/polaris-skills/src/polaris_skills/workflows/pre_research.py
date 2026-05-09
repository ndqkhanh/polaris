"""End-to-end pre-research workflow (P4): triage → init → grant draft."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from polaris_core.hooks import HookRegistry
from polaris_core.loop import AgentLoop, LoopConfig, LoopOutcome
from polaris_core.models import CrossModelPair
from polaris_core.observability import CostLedger, HIREmitter
from polaris_core.permissions import PermissionBridge, PermissionMode
from polaris_core.tools import ToolRegistry

from ..builtin.idea_triage import tools as triage_tools
from ..builtin.idea_triage.tools import (
    DecideTriageTool,
    RegisterIdeaTool,
    ScoreFeasibilityTool,
    ScoreImpactTool,
    ScoreNoveltyTool,
    TriageWorkspace,
)
from ..builtin.program_init import tools as init_tools
from ..builtin.program_init.tools import (
    AddQuestionTool,
    AddTaskTool,
    InitProgramTool,
    InitWorkspace,
    SetBudgetCapTool,
)
from ..hooks_provenance import ProvenanceClaimGate


@dataclass
class TriageResult:
    workspace: TriageWorkspace
    outcome: LoopOutcome
    decision: str
    composite: float


def run_triage(
    *,
    program_dir: Path | str,
    models: CrossModelPair,
    permission_mode: PermissionMode = PermissionMode.NORMAL,
    max_iterations: int = 16,
    instructions: str = "Triage this idea adversarially.",
) -> TriageResult:
    program_dir = Path(program_dir)
    workspace = TriageWorkspace.open(program_dir)
    triage_tools.set_workspace(workspace)

    tools = ToolRegistry()
    for tool_cls in (
        RegisterIdeaTool,
        ScoreNoveltyTool,
        ScoreFeasibilityTool,
        ScoreImpactTool,
        DecideTriageTool,
    ):
        tools.register(tool_cls())

    hooks = HookRegistry()
    hooks.register(ProvenanceClaimGate(workspace.ledger))

    emitter = HIREmitter(program_dir / ".polaris" / "events")
    cost = CostLedger(program_dir / ".polaris" / "events")
    bridge = PermissionBridge(mode=permission_mode)

    loop = AgentLoop(
        models, tools, emitter, cost,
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
                    "You are running idea-triage. Be adversarial — "
                    "argue against the idea before accepting it."
                ),
            },
            {"role": "user", "content": instructions},
        ]
    )
    return TriageResult(
        workspace=workspace,
        outcome=outcome,
        decision=workspace.decision,
        composite=workspace.scores.composite(),
    )


@dataclass
class InitResult:
    workspace: InitWorkspace
    outcome: LoopOutcome


def run_init(
    *,
    program_dir: Path | str,
    models: CrossModelPair,
    permission_mode: PermissionMode = PermissionMode.NORMAL,
    max_iterations: int = 16,
    instructions: str = "Initialise the program.",
) -> InitResult:
    program_dir = Path(program_dir)
    workspace = InitWorkspace.open(program_dir)
    init_tools.set_workspace(workspace)

    tools = ToolRegistry()
    for tool_cls in (InitProgramTool, AddQuestionTool, AddTaskTool, SetBudgetCapTool):
        tools.register(tool_cls())

    emitter = HIREmitter(program_dir / ".polaris" / "events")
    cost = CostLedger(program_dir / ".polaris" / "events")
    bridge = PermissionBridge(mode=permission_mode)

    loop = AgentLoop(
        models, tools, emitter, cost,
        config=LoopConfig(
            max_iterations=max_iterations,
            require_reviewer=models.has_reviewer(),
        ),
        permission_bridge=bridge,
    )
    outcome = loop.run(
        [
            {"role": "system", "content": "Run program-init."},
            {"role": "user", "content": instructions},
        ]
    )
    return InitResult(workspace=workspace, outcome=outcome)


__all__ = ["InitResult", "TriageResult", "run_init", "run_triage"]
