"""Heartbeat cycle-callback tests (v2.2 P28)."""
from __future__ import annotations

import json
from pathlib import Path

from polaris_core.memory.reasoning_bank.store import ReasoningBank
from polaris_daemon import CycleKind
from polaris_skills.heartbeat import (
    make_consolidate_callback,
    make_redirect_callback,
    make_reflect_callback,
)


# --- Reflect ---------------------------------------------------------------


def test_reflect_writes_one_bank_entry(tmp_path: Path) -> None:
    bank = ReasoningBank(tmp_path)
    cb = make_reflect_callback(bank)
    result = cb(tmp_path)
    assert result.kind is CycleKind.REFLECT
    assert result.ok
    assert result.notes == 1
    entries = bank.all()
    assert len(entries) == 1
    assert "heartbeat-reflect" in entries[0].tags


def test_reflect_tags_entries_so_redirect_can_filter(tmp_path: Path) -> None:
    bank = ReasoningBank(tmp_path)
    cb = make_reflect_callback(bank)
    cb(tmp_path)
    cb(tmp_path)
    reflect_entries = [e for e in bank.all() if "heartbeat-reflect" in e.tags]
    assert len(reflect_entries) >= 1


# --- Consolidate -----------------------------------------------------------


def _write_events(events_path: Path, sequences: list[list[str]]) -> None:
    events_path.parent.mkdir(parents=True, exist_ok=True)
    with events_path.open("w", encoding="utf-8") as fh:
        for seq in sequences:
            fh.write(json.dumps({"kind": "loop_start", "payload": {}}) + "\n")
            for tool in seq:
                fh.write(json.dumps({
                    "kind": "tool_call",
                    "payload": {"tool": tool, "arguments": {}},
                }) + "\n")
            fh.write(json.dumps({"kind": "loop_end", "payload": {}}) + "\n")


def test_consolidate_proposes_candidates_for_repeating_pattern(tmp_path: Path) -> None:
    events_path = tmp_path / ".polaris" / "events" / "events.jsonl"
    _write_events(events_path, [
        ["lit_search", "lit_fetch"],
        ["lit_search", "lit_fetch"],
        ["lit_search", "lit_fetch"],
    ])
    cb = make_consolidate_callback(events_path)
    result = cb(tmp_path)
    assert result.kind is CycleKind.CONSOLIDATE
    assert result.ok
    assert result.created_skills >= 1


def test_consolidate_no_events_returns_zero(tmp_path: Path) -> None:
    cb = make_consolidate_callback(tmp_path / "missing.jsonl")
    result = cb(tmp_path)
    assert result.ok
    assert result.created_skills == 0
    assert result.detail == "consolidate: no-events"


def test_consolidate_does_not_promote(tmp_path: Path) -> None:
    """BL-PROMOTE-SKILL is preserved; consolidate only proposes."""
    events_path = tmp_path / "events.jsonl"
    _write_events(events_path, [
        ["a", "b"],
        ["a", "b"],
    ])
    cb = make_consolidate_callback(events_path)
    result = cb(tmp_path)
    assert result.created_skills >= 1
    # No SKILL.md should land on disk; consolidate is propose-only.
    assert list(tmp_path.glob("**/SKILL.md")) == []


# --- Redirect --------------------------------------------------------------


def test_redirect_no_pivot_when_bank_empty(tmp_path: Path) -> None:
    bank = ReasoningBank(tmp_path)
    cb = make_redirect_callback(bank)
    result = cb(tmp_path)
    assert result.kind is CycleKind.REDIRECT
    assert result.ok
    assert result.pivot_nodes == 0


def test_redirect_emits_pivot_intent_for_underperformers(tmp_path: Path) -> None:
    bank = ReasoningBank(tmp_path)
    bank.add("h-1", trigger="t", heuristic="h1")
    bank.record_outcome("h-1", success=False)
    bank.record_outcome("h-1", success=False)
    bank.add("h-2", trigger="t", heuristic="h2")
    bank.record_outcome("h-2", success=False)
    cb = make_redirect_callback(bank)
    result = cb(tmp_path)
    assert result.ok
    assert result.pivot_nodes == 2


def test_redirect_trips_hitl_above_threshold(tmp_path: Path) -> None:
    bank = ReasoningBank(tmp_path)
    for i in range(5):
        eid = f"h-{i}"
        bank.add(eid, trigger="t", heuristic=f"h{i}")
        bank.record_outcome(eid, success=False)
    cb = make_redirect_callback(bank, hitl_threshold=3)
    result = cb(tmp_path)
    assert not result.ok
    assert result.pivot_nodes == 5
    assert "BL-HEARTBEAT-REDIRECT" in result.detail


def test_redirect_ignores_reflect_entries(tmp_path: Path) -> None:
    """Reflect entries are liveness markers; Redirect must not count them."""
    bank = ReasoningBank(tmp_path)
    reflect_cb = make_reflect_callback(bank)
    for _ in range(3):
        reflect_cb(tmp_path)
    cb = make_redirect_callback(bank)
    result = cb(tmp_path)
    assert result.ok
    assert result.pivot_nodes == 0
