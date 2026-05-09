"""End-to-end post-acceptance workflow (P5).

Drives respond-to-reviews → camera-ready → archive-program in one
session. Each stage uses its own scripted scope; the test asserts on
final state of the program directory.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from polaris_core.hooks import HookRegistry
from polaris_core.loop import AgentLoop, LoopConfig, LoopOutcome
from polaris_core.models import CrossModelPair
from polaris_core.observability import CostLedger, HIREmitter
from polaris_core.permissions import ActionKind, PermissionBridge, PermissionMode
from polaris_core.tools import ToolRegistry

from ..eternal_steps import loop_outcome_phase
from ..builtin.archive_program import tools as arc_tools
from ..builtin.archive_program.tools import (
    ArchiveProgramTool,
    ArchiveWorkspace,
)
from ..builtin.camera_ready import tools as cr_tools
from ..builtin.camera_ready.tools import (
    CameraReadyWorkspace,
    FileRetractionTool,
    ShipCameraReadyTool,
    TrackImpactTool,
)
from ..builtin.respond_to_reviews import tools as rev_tools
from ..builtin.respond_to_reviews.tools import (
    RecordCommentTool,
    RenderResponseLetterTool,
    RespondToCommentTool,
    ReviewWorkspace,
)
from ..hooks_provenance import ProvenanceClaimGate


@dataclass
class PostAcceptanceResult:
    review_workspace: ReviewWorkspace
    camera_workspace: CameraReadyWorkspace
    archive_workspace: ArchiveWorkspace
    review_outcome: LoopOutcome
    camera_outcome: LoopOutcome
    archive_outcome: LoopOutcome


def _build_loop(
    program_dir: Path,
    tools: ToolRegistry,
    models: CrossModelPair,
    *,
    permission_mode: PermissionMode,
    hooks: HookRegistry | None = None,
    pre_approved_kinds: frozenset[ActionKind] | None = None,
    max_iterations: int = 16,
) -> AgentLoop:
    return AgentLoop(
        models,
        tools,
        HIREmitter(program_dir / ".polaris" / "events"),
        CostLedger(program_dir / ".polaris" / "events"),
        config=LoopConfig(
            max_iterations=max_iterations,
            require_reviewer=models.has_reviewer(),
        ),
        permission_bridge=PermissionBridge(
            mode=permission_mode,
            pre_approved_kinds=pre_approved_kinds,
        ),
        hooks=hooks,
    )


def run(
    *,
    program_dir: Path | str,
    review_models: CrossModelPair,
    camera_models: CrossModelPair,
    archive_models: CrossModelPair,
    archive_target: Path | str,
    permission_mode: PermissionMode = PermissionMode.NORMAL,
    hitl_approved_camera_ready: bool = False,
    hitl_approved_archive: bool = False,
) -> PostAcceptanceResult:
    """Run all three stages and return their outcomes.

    HITL approvals must be passed explicitly because the camera-ready
    ship + archive write are bright-lined or always-deny actions; in
    production the human types ``approve`` at the prompt and the
    caller flips these flags.
    """
    program_dir = Path(program_dir)
    camera_pre_approved: frozenset[ActionKind] = (
        frozenset({ActionKind.CAMERA_READY_SHIP})
        if hitl_approved_camera_ready
        else frozenset()
    )
    archive_pre_approved: frozenset[ActionKind] = (
        frozenset({ActionKind.FS_WRITE_OUTSIDE})
        if hitl_approved_archive
        else frozenset()
    )

    # ----- respond-to-reviews -----
    review_ws = ReviewWorkspace.open(program_dir)
    rev_tools.set_workspace(review_ws)
    review_tools = ToolRegistry()
    for cls in (RecordCommentTool, RespondToCommentTool, RenderResponseLetterTool):
        review_tools.register(cls())
    review_hooks = HookRegistry()
    review_hooks.register(
        ProvenanceClaimGate(
            __import__(
                "polaris_core.memory.provenance.ledger", fromlist=["ProvenanceLedger"]
            ).ProvenanceLedger(program_dir)
        )
    )
    review_loop = _build_loop(
        program_dir, review_tools, review_models,
        permission_mode=permission_mode, hooks=review_hooks,
    )
    review_outcome = loop_outcome_phase(
        "review",
        lambda: review_loop.run(
            [
                {"role": "system", "content": "Triage and respond to reviews."},
                {"role": "user", "content": "Begin response cycle."},
            ]
        ),
    )

    # ----- camera-ready (+ track-impact) -----
    cam_ws = CameraReadyWorkspace.open(program_dir)
    cr_tools.set_workspace(cam_ws)
    cam_tools = ToolRegistry()
    for cls in (ShipCameraReadyTool, FileRetractionTool, TrackImpactTool):
        cam_tools.register(cls())
    cam_loop = _build_loop(
        program_dir,
        cam_tools,
        camera_models,
        permission_mode=permission_mode,
        pre_approved_kinds=camera_pre_approved,
    )
    cam_outcome = loop_outcome_phase(
        "camera_ready",
        lambda: cam_loop.run(
            [
                {"role": "system", "content": "Ship camera-ready and track impact."},
                {"role": "user", "content": "Begin camera-ready cycle."},
            ]
        ),
    )

    # ----- archive-program -----
    arc_ws = ArchiveWorkspace.open(program_dir)
    arc_tools.set_workspace(arc_ws)
    arc_reg = ToolRegistry()
    arc_reg.register(ArchiveProgramTool())
    arc_loop = _build_loop(
        program_dir,
        arc_reg,
        archive_models,
        permission_mode=permission_mode,
        pre_approved_kinds=archive_pre_approved,
    )
    arc_outcome = loop_outcome_phase(
        "archive",
        lambda: arc_loop.run(
            [
                {"role": "system", "content": "Archive the program."},
                {
                    "role": "user",
                    "content": f"Archive program to {Path(archive_target).as_posix()}.",
                },
            ]
        ),
    )

    return PostAcceptanceResult(
        review_workspace=review_ws,
        camera_workspace=cam_ws,
        archive_workspace=arc_ws,
        review_outcome=review_outcome,
        camera_outcome=cam_outcome,
        archive_outcome=arc_outcome,
    )


__all__ = ["PostAcceptanceResult", "run"]
