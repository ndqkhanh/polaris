"""End-to-end draft-preprint workflow (P3).

Drives the drafting tools through the agent loop. Reviewer audits the
final claim emission; bright-line submit step is bypassed in tests by
running in ``YOLO`` permission mode (you absolutely should not do that
in production — it's purely so the deterministic test can reach the
``submit_preprint`` tool without HITL interaction).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from polaris_core.hooks import HookRegistry
from polaris_core.loop import AgentLoop, LoopConfig, LoopOutcome
from polaris_core.models import CrossModelPair
from polaris_core.observability import CostLedger, HIREmitter
from polaris_core.permissions import PermissionBridge, PermissionMode
from polaris_core.tools import ToolRegistry

from ..builtin.draft_preprint import tools as draft_tools
from ..builtin.draft_preprint.tools import (
    AddSectionTool,
    CitePaperTool,
    DraftWorkspace,
    RenderDraftTool,
    ReviewAnonymityTool,
    ReviewClaimCoverageTool,
    ReviewRelatedWorkTool,
    SetFrontmatterTool,
    SubmitPreprintTool,
    SubmitVenueTool,
)
from ..hooks_provenance import ProvenanceClaimGate


@dataclass
class DraftResult:
    """Returned by :func:`run`."""

    workspace: DraftWorkspace
    outcome: LoopOutcome
    wiki_slugs: list[str]


def run(
    *,
    program_dir: Path | str,
    models: CrossModelPair,
    permission_mode: PermissionMode = PermissionMode.NORMAL,
    max_iterations: int = 24,
    instructions: str = "Draft and submit the preprint.",
) -> DraftResult:
    program_dir = Path(program_dir)
    workspace = DraftWorkspace.open(program_dir)
    draft_tools.set_workspace(workspace)

    tools = ToolRegistry()
    for tool_cls in (
        SetFrontmatterTool,
        AddSectionTool,
        CitePaperTool,
        RenderDraftTool,
        ReviewAnonymityTool,
        ReviewClaimCoverageTool,
        ReviewRelatedWorkTool,
        SubmitPreprintTool,
        SubmitVenueTool,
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
                    "You are running the draft-preprint skill. Set "
                    "frontmatter, add sections, cite papers, run the "
                    "review checks, render the draft, and only then "
                    "consider submission."
                ),
            },
            {"role": "user", "content": instructions},
        ]
    )

    return DraftResult(
        workspace=workspace,
        outcome=outcome,
        wiki_slugs=list(workspace.wiki.slugs()),
    )


__all__ = ["DraftResult", "run"]
