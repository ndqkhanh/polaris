"""Phase 1b: Reasoning Bank tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_core.memory import ReasoningBank


def test_add_and_get_entry(tmp_path: Path) -> None:
    bank = ReasoningBank(tmp_path)
    e = bank.add(
        "lit-survey-review-first",
        trigger="lit-survey for new domain",
        heuristic="always pull review papers first",
        rationale="they index recent work and frame the open questions",
        tags=["lit-survey"],
    )
    assert e.id == "lit-survey-review-first"
    assert bank.has(e.id)
    assert bank.get(e.id).heuristic == "always pull review papers first"


def test_add_duplicate_id_raises(tmp_path: Path) -> None:
    bank = ReasoningBank(tmp_path)
    bank.add("e1", trigger="t", heuristic="h")
    with pytest.raises(ValueError):
        bank.add("e1", trigger="t", heuristic="h")


def test_record_outcome_updates_score_and_signals(tmp_path: Path) -> None:
    bank = ReasoningBank(tmp_path)
    bank.add("e1", trigger="t", heuristic="h")
    bank.record_outcome("e1", success=True)
    bank.record_outcome("e1", success=True)
    bank.record_outcome("e1", success=False)
    e = bank.get("e1")
    assert e.positive_signals == 2
    assert e.negative_signals == 1
    assert e.score == 1


def test_record_outcome_unknown_raises(tmp_path: Path) -> None:
    bank = ReasoningBank(tmp_path)
    with pytest.raises(KeyError):
        bank.record_outcome("nope", success=True)


def test_score_caps_at_plus_minus_100(tmp_path: Path) -> None:
    bank = ReasoningBank(tmp_path)
    bank.add("e1", trigger="t", heuristic="h")
    for _ in range(150):
        bank.record_outcome("e1", success=True)
    assert bank.get("e1").score == 100
    bank.add("e2", trigger="t", heuristic="h")
    for _ in range(150):
        bank.record_outcome("e2", success=False)
    assert bank.get("e2").score == -100


def test_top_n_orders_by_score_desc(tmp_path: Path) -> None:
    bank = ReasoningBank(tmp_path)
    bank.add("a", trigger="t", heuristic="h")
    bank.add("b", trigger="t", heuristic="h")
    bank.add("c", trigger="t", heuristic="h")
    bank.record_outcome("a", success=True)
    bank.record_outcome("a", success=True)
    bank.record_outcome("b", success=True)
    bank.record_outcome("c", success=False)
    top = bank.top_n(n=3)
    assert [e.id for e in top] == ["a", "b", "c"]


def test_top_n_filters_by_tag(tmp_path: Path) -> None:
    bank = ReasoningBank(tmp_path)
    bank.add("a", trigger="t", heuristic="h", tags=["lit"])
    bank.add("b", trigger="t", heuristic="h", tags=["exp"])
    bank.add("c", trigger="t", heuristic="h", tags=["lit"])
    only_lit = bank.top_n(n=10, tag="lit")
    assert {e.id for e in only_lit} == {"a", "c"}


def test_bank_replays_from_disk(tmp_path: Path) -> None:
    b1 = ReasoningBank(tmp_path)
    b1.add("e1", trigger="t", heuristic="h")
    b1.record_outcome("e1", success=True)
    b2 = ReasoningBank(tmp_path)
    assert b2.has("e1")
    assert b2.get("e1").positive_signals == 1
    assert b2.get("e1").score == 1
