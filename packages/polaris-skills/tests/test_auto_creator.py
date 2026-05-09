"""Phase 7b: skill auto-creator tests."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from polaris_core.permissions import (
    ActionKind,
    PermissionBridge,
    PermissionMode,
)
from polaris_skills.auto_creator import (
    HeldOutEval,
    PatternDetector,
    eval_candidate,
    promote_candidate,
    propose_candidate,
)


def _write_events(path: Path, sequences: list[list[str]]) -> None:
    """Write a synthetic events.jsonl from the given tool sequences."""
    rows: list[dict] = []
    for i, seq in enumerate(sequences):
        rows.append({"kind": "loop_start", "payload": {"loop": i}})
        for tool in seq:
            rows.append(
                {
                    "kind": "tool_call",
                    "payload": {"tool": tool, "arguments": {"x": tool}},
                }
            )
        rows.append({"kind": "loop_end", "payload": {"loop": i}})
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def test_pattern_detector_finds_repeating_subsequences(tmp_path: Path) -> None:
    events = tmp_path / "events.jsonl"
    _write_events(
        events,
        sequences=[
            ["lit_search", "lit_fetch", "lit_summarise"],
            ["lit_search", "lit_fetch", "lit_summarise"],
            ["lit_search", "lit_fetch"],
        ],
    )
    det = PatternDetector(events)
    patterns = det.patterns(min_length=2, max_length=4, min_occurrences=2)
    assert any(
        p.tools == ("lit_search", "lit_fetch", "lit_summarise") for p in patterns
    )


def test_pattern_detector_returns_empty_when_no_events(tmp_path: Path) -> None:
    det = PatternDetector(tmp_path / "missing.jsonl")
    assert det.patterns() == ()


def test_propose_candidate_renders_valid_skill_md() -> None:
    from polaris_skills.auto_creator.detector import ToolPattern
    pattern = ToolPattern(
        tools=("a_tool", "b_tool"),
        occurrences=3,
        sample_arguments=({"a": 1}, {"b": 2}),
    )
    cand = propose_candidate(pattern)
    assert "auto-a-tool-b-tool" in cand.name or cand.name.startswith("auto-")
    assert "name:" in cand.skill_md
    assert "a_tool" in cand.skill_md
    assert "b_tool" in cand.skill_md


def test_propose_candidate_rejects_short_pattern() -> None:
    from polaris_skills.auto_creator.detector import ToolPattern
    with pytest.raises(ValueError):
        propose_candidate(ToolPattern(tools=("only",)))


def test_eval_candidate_passes_when_thresholds_met() -> None:
    from polaris_skills.auto_creator.detector import ToolPattern
    pattern = ToolPattern(tools=("a", "b"), occurrences=2)
    cand = propose_candidate(pattern)
    held_out_synthesis = "the cat sat on the mat. a paper said cats like mats."
    held_out_claims = [
        {
            "text": "the cat sat on the mat",
            "evidence": ["the cat sat on the mat"],
        },
        {
            "text": "cats like mats",
            "evidence": ["cats like mats according to a paper"],
        },
    ]
    audited = [
        {"emitter": "exec", "reviewer": "rev", "verdict": "supported"},
    ]
    family_of = {"exec": "anthropic", "rev": "openai"}
    result = eval_candidate(
        cand,
        held_out_synthesis=held_out_synthesis,
        held_out_claims=held_out_claims,
        audited_claims=audited,
        family_of=family_of,
    )
    assert result.pass_
    assert result.coverage_score >= 0.6
    assert result.faithfulness_score >= 0.6
    assert result.invariant_violations == 0


def test_eval_candidate_fails_when_invariant_broken() -> None:
    from polaris_skills.auto_creator.detector import ToolPattern
    cand = propose_candidate(ToolPattern(tools=("a", "b")))
    audited = [
        {"emitter": "exec", "reviewer": "exec2", "verdict": "supported"},
    ]
    # Same family — should violate.
    family_of = {"exec": "anthropic", "exec2": "anthropic"}
    result = eval_candidate(
        cand,
        held_out_synthesis="x",
        held_out_claims=[
            {"text": "x", "evidence": ["x"]},
        ],
        audited_claims=audited,
        family_of=family_of,
    )
    assert not result.pass_
    assert result.invariant_violations >= 1


def test_promote_candidate_writes_skill_md(tmp_path: Path) -> None:
    from polaris_skills.auto_creator.detector import ToolPattern
    cand = propose_candidate(ToolPattern(tools=("a", "b")))
    held = HeldOutEval()
    # Build a passing held-out result manually.
    from polaris_skills.auto_creator.gate import HeldOutResult
    result = HeldOutResult(
        candidate_name=cand.name,
        coverage_score=1.0,
        faithfulness_score=1.0,
        invariant_violations=0,
        pass_=True,
    )
    bridge = PermissionBridge(
        mode=PermissionMode.NORMAL,
        pre_approved_kinds=frozenset({ActionKind.SKILL_PROMOTE}),
    )
    target_root = tmp_path / "registry"
    out = promote_candidate(cand, result, target_root, bridge=bridge)
    assert out.promoted is True
    assert out.target_path is not None
    assert (out.target_path / "SKILL.md").exists()
    assert (out.target_path / "tools.py").exists()
    assert "promote" in out.decision.reason.lower()
    del held


def test_promote_candidate_blocked_by_failed_held_out(tmp_path: Path) -> None:
    from polaris_skills.auto_creator.detector import ToolPattern
    from polaris_skills.auto_creator.gate import HeldOutResult
    cand = propose_candidate(ToolPattern(tools=("a", "b")))
    failing = HeldOutResult(
        candidate_name=cand.name,
        coverage_score=0.1,
        faithfulness_score=0.1,
        invariant_violations=0,
        pass_=False,
    )
    bridge = PermissionBridge(
        mode=PermissionMode.NORMAL,
        pre_approved_kinds=frozenset({ActionKind.SKILL_PROMOTE}),
    )
    out = promote_candidate(cand, failing, tmp_path, bridge=bridge)
    assert out.promoted is False
    assert out.target_path is None


def test_promote_candidate_blocked_when_bridge_asks(tmp_path: Path) -> None:
    """Without HITL pre-approval the bridge ASKs and promotion fails."""
    from polaris_skills.auto_creator.detector import ToolPattern
    from polaris_skills.auto_creator.gate import HeldOutResult
    cand = propose_candidate(ToolPattern(tools=("a", "b")))
    passing = HeldOutResult(
        candidate_name=cand.name,
        coverage_score=1.0,
        faithfulness_score=1.0,
        invariant_violations=0,
        pass_=True,
    )
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    out = promote_candidate(cand, passing, tmp_path, bridge=bridge)
    assert out.promoted is False
    assert out.decision.is_bright_line
    assert out.decision.bright_line is not None
    assert out.decision.bright_line.code == "BL-PROMOTE-SKILL"
