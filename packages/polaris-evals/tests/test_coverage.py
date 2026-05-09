"""Phase 1g: claim coverage tests."""
from __future__ import annotations

import pytest

from polaris_evals import score_claim_coverage


def test_empty_synthesis_returns_zero_with_no_sentences() -> None:
    cov = score_claim_coverage("", ["a claim"])
    assert cov.score == 0.0
    assert cov.total_sentences == 0


def test_no_claims_means_zero_coverage_with_uncovered_sentences() -> None:
    cov = score_claim_coverage(
        "Stale indices fail. Retriever drift fails too.",
        [],
    )
    assert cov.score == 0.0
    assert cov.total_sentences == 2
    assert len(cov.uncovered_sentences) == 2


def test_full_coverage_when_each_sentence_has_a_supporting_claim() -> None:
    cov = score_claim_coverage(
        "Stale indices fail badly. Retriever drift causes outages.",
        [
            "Stale indices fail badly under load",
            "Retriever drift causes outages over time",
        ],
    )
    assert cov.score == pytest.approx(1.0)
    assert cov.covered_sentences == 2
    assert cov.uncovered_sentences == ()


def test_partial_coverage_reports_only_uncovered_sentences() -> None:
    cov = score_claim_coverage(
        "Stale indices fail badly. Quantum entanglement is unrelated.",
        ["Stale indices fail badly under load"],
    )
    assert cov.score == pytest.approx(0.5)
    assert cov.covered_sentences == 1
    assert cov.uncovered_sentences == ("Quantum entanglement is unrelated.",)


def test_threshold_controls_coverage_decision() -> None:
    syn = "Stale indices and retriever drift dominate failure modes."
    claims = ["stale and drift"]
    lax = score_claim_coverage(syn, claims, threshold=0.1)
    strict = score_claim_coverage(syn, claims, threshold=0.9)
    assert lax.covered_sentences == 1
    assert strict.covered_sentences == 0
