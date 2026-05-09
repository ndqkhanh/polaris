"""Phase 1a: HIR emitter + cost ledger tests."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from polaris_core.observability import (
    CostEntry,
    CostLedger,
    HIREmitter,
    HIREventKind,
    redact,
)


def test_redact_masks_known_secret_shapes() -> None:
    cases = [
        "AKIAXXXXXXXXXXXXXXXX",
        "ghp_XXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
        "Bearer XXXXXXXXXXXXXXXXXXXX",
        "sk_live_XXXXXXXXXXXXXXXX",
        "sk-XXXXXXXXXXXXXXXXXXXX",
        "AIzaXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",   # 35 chars after AIza
    ]
    for c in cases:
        out = redact(c)
        assert "[REDACTED]" in out, f"failed to redact: {c!r} -> {out!r}"


def test_redact_passes_innocuous_strings_through() -> None:
    assert redact("hello world") == "hello world"
    assert redact("the quick brown fox") == "the quick brown fox"


def test_emitter_creates_session_dir(tmp_path: Path) -> None:
    target = tmp_path / "deeper" / "session-1"
    em = HIREmitter(target)
    assert target.is_dir()
    assert em.path == target / "events.jsonl"


def test_emitter_writes_jsonl_lines(tmp_path: Path) -> None:
    em = HIREmitter(tmp_path)
    em.emit(HIREventKind.AGENT_LOOP_START, {"initial_message_count": 1})
    em.emit(HIREventKind.AGENT_LOOP_STEP, {"iteration": 1})
    em.emit(HIREventKind.AGENT_LOOP_END, {"iterations": 1})

    lines = em.path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    parsed = [json.loads(line) for line in lines]
    kinds = [p["kind"] for p in parsed]
    assert kinds == [
        "AgentLoop.start",
        "AgentLoop.step",
        "AgentLoop.end",
    ]


def test_emitter_redacts_secret_in_payload(tmp_path: Path) -> None:
    em = HIREmitter(tmp_path)
    em.emit(
        HIREventKind.MODEL_CALL,
        {"prompt": "use Bearer abcdefghijklmnopqrstuvwxyz to call the api"},
    )
    line = em.path.read_text(encoding="utf-8")
    assert "Bearer abcdefghijklmnopqrstuvwxyz" not in line
    assert "[REDACTED]" in line


def test_emitter_timestamps_are_strictly_monotonic(tmp_path: Path) -> None:
    em = HIREmitter(tmp_path)
    a = em.emit(HIREventKind.MODEL_CALL, {})
    b = em.emit(HIREventKind.MODEL_CALL, {})
    c = em.emit(HIREventKind.MODEL_CALL, {})
    assert a.ts < b.ts < c.ts


def test_emitter_redacts_nested_payload(tmp_path: Path) -> None:
    em = HIREmitter(tmp_path)
    em.emit(
        HIREventKind.MODEL_CALL,
        {"args": {"headers": ["Bearer abcdefghijklmnopqrstuv"]}},
    )
    line = em.path.read_text(encoding="utf-8")
    assert "[REDACTED]" in line


def test_cost_ledger_appends_and_totals(tmp_path: Path) -> None:
    ledger = CostLedger(tmp_path)
    ledger.append(
        CostEntry(
            ts=1.0, model_id="m1", family="anthropic", tier="fast",
            tokens_in=10, tokens_out=5, cost_usd=0.001,
        )
    )
    ledger.append(
        CostEntry(
            ts=2.0, model_id="m2", family="openai", tier="smart",
            tokens_in=20, tokens_out=15, cost_usd=0.005, purpose="reviewer",
        )
    )
    assert ledger.total_usd() == pytest.approx(0.006)
    entries = ledger.entries()
    assert len(entries) == 2
    assert entries[1].purpose == "reviewer"


def test_cost_ledger_load_round_trips(tmp_path: Path) -> None:
    ledger = CostLedger(tmp_path)
    ledger.append(
        CostEntry(
            ts=1.0, model_id="m1", family="anthropic", tier="fast",
            tokens_in=10, tokens_out=5, cost_usd=0.001,
        )
    )
    loaded = CostLedger.load(tmp_path)
    assert loaded.total_usd() == pytest.approx(0.001)
    assert loaded.entries()[0].model_id == "m1"
