"""Tournament + Elo orchestration tests (v2.2 P32)."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_core.orchestration import (
    CrossFamilyInvariantError,
    Debate,
    DebateResult,
    EloEntry,
    EloLedger,
    GateThreshold,
    Hypothesis,
    HypothesisPool,
    MetaReview,
    MutationKind,
    Tournament,
    evaluate_threshold,
    expected_score,
    propose_mutations,
    schedule_neighbours,
    update_elo,
)


# --- Elo math --------------------------------------------------------------


def test_elo_expected_score_symmetric() -> None:
    assert expected_score(1500, 1500) == pytest.approx(0.5)
    assert expected_score(1600, 1500) > 0.5
    assert expected_score(1400, 1500) < 0.5


def test_elo_update_winner_gains_loser_loses() -> None:
    a, b = update_elo(1500, 1500, score_a=1.0, k=24)
    assert a > 1500
    assert b < 1500
    assert (a - 1500) == pytest.approx(1500 - b)


def test_elo_update_draw_no_change_when_equal() -> None:
    a, b = update_elo(1500, 1500, score_a=0.5, k=24)
    assert a == pytest.approx(1500)
    assert b == pytest.approx(1500)


def test_elo_update_score_out_of_range_raises() -> None:
    with pytest.raises(ValueError):
        update_elo(1500, 1500, score_a=1.5, k=24)


# --- EloLedger -------------------------------------------------------------


def test_elo_ledger_round_trip(tmp_path: Path) -> None:
    ledger = EloLedger(tmp_path / "tournament.jsonl")
    entry = EloEntry(
        debate_id="d1", a_id="h-a", b_id="h-b",
        a_rating_before=1500.0, b_rating_before=1500.0,
        a_rating_after=1512.0, b_rating_after=1488.0,
        score_a=1.0, judge_family="anthropic", ts=1.0,
    )
    ledger.append(entry)
    # Reload from disk; ratings should round-trip.
    fresh = EloLedger(tmp_path / "tournament.jsonl")
    assert fresh.rating("h-a") == 1512.0
    assert fresh.rating("h-b") == 1488.0


def test_elo_ledger_default_rating_for_unknown_id(tmp_path: Path) -> None:
    ledger = EloLedger(tmp_path / "tournament.jsonl")
    assert ledger.rating("nonexistent") == EloLedger.DEFAULT_RATING


# --- Pool ------------------------------------------------------------------


def test_hypothesis_pool_dedupe() -> None:
    pool = HypothesisPool()
    pool.add(Hypothesis(hypothesis_id="h1", claim="x"))
    with pytest.raises(ValueError):
        pool.add(Hypothesis(hypothesis_id="h1", claim="y"))


# --- Debate + cross-family invariant ---------------------------------------


def _families(mapping: dict[str, str]):
    return lambda hid: mapping.get(hid, "openai")


def test_debate_refuses_when_judge_family_matches_candidate() -> None:
    debate = Debate(
        judge_family="openai",
        family_lookup=_families({"h-a": "openai", "h-b": "anthropic"}),
    )
    a = Hypothesis(hypothesis_id="h-a", claim="x")
    b = Hypothesis(hypothesis_id="h-b", claim="y")
    with pytest.raises(CrossFamilyInvariantError):
        debate.evaluate(a, b)


def test_debate_more_evidence_wins() -> None:
    debate = Debate(
        judge_family="anthropic",
        family_lookup=_families({"h-a": "openai", "h-b": "google"}),
    )
    a = Hypothesis(hypothesis_id="h-a", claim="alpha", evidence_ids=("e1", "e2"))
    b = Hypothesis(hypothesis_id="h-b", claim="beta",  evidence_ids=("e1",))
    result = debate.evaluate(a, b)
    assert result.score_a == 1.0
    assert "evidence" in result.rationale


def test_debate_full_tie_returns_draw() -> None:
    debate = Debate(
        judge_family="anthropic",
        family_lookup=_families({"h-a": "openai", "h-b": "google"}),
    )
    a = Hypothesis(hypothesis_id="h-a", claim="same", evidence_ids=("e",))
    b = Hypothesis(hypothesis_id="h-b", claim="same", evidence_ids=("e",))
    result = debate.evaluate(a, b)
    assert result.score_a == 0.5


# --- Proximity -------------------------------------------------------------


def test_schedule_neighbours_prefers_high_overlap_pairs() -> None:
    pool = [
        Hypothesis(hypothesis_id="h1", claim="cross-family adversarial review"),
        Hypothesis(hypothesis_id="h2", claim="cross-family adversarial debate"),
        Hypothesis(hypothesis_id="h3", claim="completely unrelated topic about bananas"),
    ]
    pairs = schedule_neighbours(pool, max_pairs_per_hypothesis=1)
    assert pairs
    # The high-overlap pair (h1, h2) should land first.
    first = pairs[0]
    assert {first[0].hypothesis_id, first[1].hypothesis_id} == {"h1", "h2"}


def test_schedule_neighbours_empty_when_pool_too_small() -> None:
    assert schedule_neighbours([Hypothesis(hypothesis_id="h", claim="x")]) == []


# --- Evolution -------------------------------------------------------------


def test_propose_mutations_returns_one_child_per_kind() -> None:
    parent = Hypothesis(hypothesis_id="p", claim="base")
    neighbour = Hypothesis(hypothesis_id="n", claim="neighbour")
    children = propose_mutations(parent, neighbour=neighbour)
    assert len(children) == 3
    kinds = [c.hypothesis_id.split("::")[1] for c in children]
    assert kinds == ["generalise", "specialise", "cross_pollinate"]
    for c in children:
        assert c.ancestor_id == "p"
        assert c.generation == 1


def test_propose_mutations_skips_cross_pollinate_without_neighbour() -> None:
    parent = Hypothesis(hypothesis_id="p", claim="base")
    children = propose_mutations(parent)
    assert len(children) == 2
    kinds = [c.hypothesis_id.split("::")[1] for c in children]
    assert "cross_pollinate" not in kinds


# --- Threshold + MetaReview ------------------------------------------------


def test_evaluate_threshold_default_passes_everything() -> None:
    h = Hypothesis(hypothesis_id="h", claim="x")
    ok, _ = evaluate_threshold(h, rating=800.0, threshold=GateThreshold())
    assert ok


def test_evaluate_threshold_elo_min_blocks() -> None:
    h = Hypothesis(hypothesis_id="h", claim="x", evidence_ids=("e1", "e2"))
    ok, reason = evaluate_threshold(
        h, rating=1100.0, threshold=GateThreshold(elo_min=1200.0),
    )
    assert not ok
    assert "BL-TOURNAMENT-PROMOTE" in reason


def test_evaluate_threshold_evidence_min_blocks() -> None:
    h = Hypothesis(hypothesis_id="h", claim="x", evidence_ids=("e1",))
    ok, reason = evaluate_threshold(
        h, rating=1500.0, threshold=GateThreshold(evidence_count_min=3),
    )
    assert not ok
    assert "evidence_count" in reason


def test_meta_review_surfaces_top_crossing_threshold() -> None:
    pool_top = [
        (Hypothesis(hypothesis_id="h-low",  claim="x", evidence_ids=("e1", "e2", "e3")), 1100.0),
        (Hypothesis(hypothesis_id="h-good", claim="y", evidence_ids=("e1", "e2", "e3")), 1300.0),
    ]
    review = MetaReview(threshold=GateThreshold(elo_min=1200.0, evidence_count_min=3))
    surfaced = review.surface(pool_top)
    assert surfaced is not None
    hypothesis, rating, _ = surfaced
    assert hypothesis.hypothesis_id == "h-good"
    assert rating == 1300.0


def test_meta_review_returns_none_when_nothing_crosses() -> None:
    pool_top = [
        (Hypothesis(hypothesis_id="h-low", claim="x"), 1100.0),
    ]
    review = MetaReview(threshold=GateThreshold(elo_min=1500.0))
    assert review.surface(pool_top) is None


# --- Tournament end-to-end -------------------------------------------------


def test_tournament_runs_round_and_persists_ratings(tmp_path: Path) -> None:
    pool = HypothesisPool()
    pool.add(Hypothesis(hypothesis_id="h-strong", claim="cross-family review",
                        evidence_ids=("e1", "e2")))
    pool.add(Hypothesis(hypothesis_id="h-weak", claim="cross-family review weak",
                        evidence_ids=("e1",)))
    debate = Debate(
        judge_family="anthropic",
        family_lookup=_families({"h-strong": "openai", "h-weak": "google"}),
    )
    tournament = Tournament.at(
        pool=pool, ledger_path=tmp_path / "tournament.jsonl", debate=debate,
    )
    results = tournament.run_round()
    assert len(results) == 1
    assert results[0].score_a == 1.0   # h-strong wins (more evidence)
    top = tournament.top(n=2)
    assert top[0][0].hypothesis_id == "h-strong"
    assert top[0][1] > top[1][1]
