"""End-to-end ``research-lit`` orchestrator.

``run(question, program_dir, executor=..., reviewer=..., corpus=...)``
wires up a fresh session-scoped runtime, registers the lit-survey tools,
attaches the ClaimGate hook against the program's provenance ledger,
runs the agent loop, and returns a ``LitSurveyResult`` describing the
artifacts produced.

The orchestrator is provider-agnostic: any ``CrossModelPair`` works.
For tests and local development, callers pass a ``MockExecutor`` whose
script walks the canonical search → fetch → summarise → synthesise →
emit-claim sequence.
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

from ..builtin.research_lit import tools as lit_tools
from ..builtin.research_lit.tools import (
    LitEmitClaimTool,
    LiteratureCorpus,
    LitFetchTool,
    LitSearchTool,
    LitSummariseTool,
    LitSynthesiseTool,
    LitWorkspace,
)
from ..hooks_provenance import ProvenanceClaimGate


@dataclass
class LitSurveyResult:
    """Summary returned by :func:`run`."""

    question: str
    workspace: LitWorkspace
    outcome: LoopOutcome
    paper_ids: list[str] = field(default_factory=list)
    wiki_slugs: list[str] = field(default_factory=list)
    claim_ids: list[str] = field(default_factory=list)


def run(
    question: str,
    program_dir: Path | str,
    *,
    models: CrossModelPair,
    corpus: LiteratureCorpus | None = None,
    permission_mode: PermissionMode = PermissionMode.NORMAL,
    max_iterations: int = 16,
) -> LitSurveyResult:
    """Run the lit-survey workflow end-to-end.

    The caller provides the ``models`` (executor + optional reviewer)
    and the ``corpus``. Memory, tool registry, hooks, and bridge are
    constructed here.
    """
    program_dir = Path(program_dir)
    if corpus is not None:
        lit_tools.set_corpus(corpus)

    workspace = LitWorkspace.open(program_dir)
    workspace.ensure_program_node(title=f"Program: {question}")
    lit_tools.set_workspace(workspace)

    tools = ToolRegistry()
    for tool_cls in (
        LitSearchTool,
        LitFetchTool,
        LitSummariseTool,
        LitSynthesiseTool,
        LitEmitClaimTool,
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
                    "You are running the research-lit skill. Drive the "
                    "search → fetch → summarise → synthesise → "
                    "emit_claim sequence and stop when every claim has "
                    "provenance."
                ),
            },
            {"role": "user", "content": question},
        ]
    )

    return LitSurveyResult(
        question=question,
        workspace=workspace,
        outcome=outcome,
        paper_ids=[
            n.data.get("paper_id", "")
            for n in workspace.graph.all_nodes()
            if n.kind.value == "paper"
        ],
        wiki_slugs=list(workspace.wiki.slugs()),
        claim_ids=[c.claim_id for c in workspace.ledger.all()],
    )


__all__ = ["LitSurveyResult", "run"]
