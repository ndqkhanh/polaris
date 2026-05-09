"""Phase 5: post-acceptance workflow E2E + bright-line behaviour."""
from __future__ import annotations

import json
from pathlib import Path

from polaris_core.models import (
    CrossModelPair,
    MockExecutor,
    MockReviewer,
    ScriptedResponse,
    ToolCallRequest,
)
from polaris_core.permissions import (
    ActionKind,
    PermissionBridge,
    PermissionMode,
    PermissionVerdict,
    ResearchAction,
)
from polaris_skills.workflows.post_acceptance import run


def _review_script() -> list[ScriptedResponse]:
    return [
        ScriptedResponse(
            text="record c1",
            tool_calls=(
                ToolCallRequest(
                    id="t1",
                    name="record_comment",
                    arguments={
                        "comment_id": "c1",
                        "reviewer": "R1",
                        "severity": "high",
                        "text": "The ablation table is missing a no-LayerNorm baseline.",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="record c2",
            tool_calls=(
                ToolCallRequest(
                    id="t2",
                    name="record_comment",
                    arguments={
                        "comment_id": "c2",
                        "reviewer": "R2",
                        "severity": "low",
                        "text": "Consider citing Smith 2024.",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="respond c1",
            tool_calls=(
                ToolCallRequest(
                    id="t3",
                    name="respond_to_comment",
                    arguments={
                        "comment_id": "c1",
                        "response_text": (
                            "Added the no-LayerNorm baseline; see updated "
                            "Table 2 (run-3)."
                        ),
                        "action_taken": "accept",
                        "evidence_locator": "lab_notebook:run-3",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="respond c2",
            tool_calls=(
                ToolCallRequest(
                    id="t4",
                    name="respond_to_comment",
                    arguments={
                        "comment_id": "c2",
                        "response_text": "Added Smith 2024 to related work.",
                        "action_taken": "accept",
                        "evidence_locator": "wiki:related-work",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="render letter",
            tool_calls=(
                ToolCallRequest(
                    id="t5",
                    name="render_response_letter",
                    arguments={"slug": "v2"},
                ),
            ),
        ),
        ScriptedResponse(text="done"),
    ]


def _camera_script() -> list[ScriptedResponse]:
    return [
        ScriptedResponse(
            text="ship cr",
            tool_calls=(
                ToolCallRequest(
                    id="cr1",
                    name="ship_camera_ready",
                    arguments={
                        "slug": "ln-vs-bn-cifar10",
                        "venue": "ICML-2026",
                        "doi": "10.5555/icml-2026-001",
                        "signoff_authors": ["Polaris Author"],
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="track citation",
            tool_calls=(
                ToolCallRequest(
                    id="cr2",
                    name="track_impact",
                    arguments={
                        "kind": "citation",
                        "source": "OpenReview",
                        "ref": "https://openreview.net/forum?id=xyz",
                    },
                ),
            ),
        ),
        ScriptedResponse(text="done"),
    ]


def _archive_script(target: Path) -> list[ScriptedResponse]:
    return [
        ScriptedResponse(
            text="archive",
            tool_calls=(
                ToolCallRequest(
                    id="ar1",
                    name="archive_program",
                    arguments={"target_dir": target.as_posix()},
                ),
            ),
        ),
        ScriptedResponse(text="done"),
    ]


def test_post_acceptance_workflow_end_to_end(tmp_path: Path) -> None:
    program_dir = tmp_path / "program"
    program_dir.mkdir()
    archive_target = tmp_path / "archive"

    review_pair = CrossModelPair(
        executor=MockExecutor(script=_review_script()),
        reviewer=MockReviewer(script=[ScriptedResponse(text="ok")]),
    )
    camera_pair = CrossModelPair(
        executor=MockExecutor(script=_camera_script()),
        reviewer=MockReviewer(script=[ScriptedResponse(text="ok")]),
    )
    archive_pair = CrossModelPair(
        executor=MockExecutor(script=_archive_script(archive_target)),
        reviewer=MockReviewer(script=[ScriptedResponse(text="ok")]),
    )

    result = run(
        program_dir=program_dir,
        review_models=review_pair,
        camera_models=camera_pair,
        archive_models=archive_pair,
        archive_target=archive_target,
        hitl_approved_camera_ready=True,
        hitl_approved_archive=True,
    )

    # All comments resolved, response letter rendered.
    assert "response-v2" in tuple(result.review_workspace.wiki.slugs())
    assert all(c.is_resolved for c in result.review_workspace.comments.values())

    # Camera-ready DOI persisted in config.
    cfg_path = program_dir / "polaris-config.json"
    assert cfg_path.exists()
    cfg = json.loads(cfg_path.read_text())
    assert cfg["camera_ready"]["doi"] == "10.5555/icml-2026-001"

    # Impact log appended.
    impact = (program_dir / "impact.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(impact) == 1

    # Archive directory has a manifest with file count.
    manifest_path = archive_target / "archive-manifest.json"
    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_text())
    assert manifest["file_count"] >= 1
    assert all(h.startswith("sha256:") for h in manifest["files"].values())


def test_render_response_letter_blocks_when_unresolved(tmp_path: Path) -> None:
    """Render must refuse if any comment is still open."""
    bad_review_script = [
        ScriptedResponse(
            text="record only",
            tool_calls=(
                ToolCallRequest(
                    id="t1",
                    name="record_comment",
                    arguments={
                        "comment_id": "c1",
                        "reviewer": "R",
                        "severity": "low",
                        "text": "x",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="render too early",
            tool_calls=(
                ToolCallRequest(
                    id="t2",
                    name="render_response_letter",
                    arguments={"slug": "early"},
                ),
            ),
        ),
        ScriptedResponse(text="done"),
    ]
    review_pair = CrossModelPair(
        executor=MockExecutor(script=bad_review_script),
        reviewer=MockReviewer(script=[ScriptedResponse(text="ok")]),
    )
    cam_pair = CrossModelPair(
        executor=MockExecutor(script=[ScriptedResponse(text="skip")]),
        reviewer=MockReviewer(script=[ScriptedResponse(text="ok")]),
    )
    arc_pair = CrossModelPair(
        executor=MockExecutor(script=[ScriptedResponse(text="skip")]),
        reviewer=MockReviewer(script=[ScriptedResponse(text="ok")]),
    )
    program_dir = tmp_path / "p"
    program_dir.mkdir()
    archive = tmp_path / "a"
    result = run(
        program_dir=program_dir,
        review_models=review_pair,
        camera_models=cam_pair,
        archive_models=arc_pair,
        archive_target=archive,
    )
    # The early render attempt raises a ToolError; nothing is written.
    assert "response-early" not in tuple(result.review_workspace.wiki.slugs())


def test_camera_ready_is_bright_lined_in_normal_mode() -> None:
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    decision = bridge.decide(
        ResearchAction(
            kind=ActionKind.CAMERA_READY_SHIP,
            summary="ship final",
            target="10.5555/x",
        )
    )
    assert decision.verdict is PermissionVerdict.ASK
    assert decision.is_bright_line
    assert decision.bright_line is not None
    assert decision.bright_line.code == "BL-CAMERA-READY-SHIP"


def test_retraction_is_bright_lined_in_normal_mode() -> None:
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    decision = bridge.decide(
        ResearchAction(
            kind=ActionKind.RETRACTION_FILE,
            summary="file retraction",
            target="10.5555/x",
        )
    )
    assert decision.verdict is PermissionVerdict.ASK
    assert decision.bright_line is not None
    assert decision.bright_line.code == "BL-RETRACTION"
