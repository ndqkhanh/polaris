"""Phase 1g: faithfulness rubric tests."""
from __future__ import annotations

import pytest

from polaris_evals import score_faithfulness


def test_perfect_overlap_scores_one() -> None:
    s = score_faithfulness(
        "Cats love fish",
        ["Many cats love fish indeed."],
    )
    assert s.score == pytest.approx(1.0)
    assert s.unsupported_tokens == ()


def test_zero_overlap_scores_zero() -> None:
    s = score_faithfulness(
        "Quantum entanglement violates locality",
        ["Cats love fish indeed."],
    )
    assert s.score == pytest.approx(0.0)
    assert "quantum" in s.unsupported_tokens
    assert "entanglement" in s.unsupported_tokens


def test_partial_overlap_scores_in_between() -> None:
    s = score_faithfulness(
        "Cats love quantum fish",
        ["Cats love fish indeed."],
    )
    assert 0.5 < s.score < 1.0
    assert "quantum" in s.unsupported_tokens
    assert "cats" in s.supported_tokens


def test_empty_claim_returns_zero_with_no_tokens() -> None:
    s = score_faithfulness("the and of in", ["body text here"])
    assert s.score == 0.0
    assert s.supported_tokens == ()
    assert s.unsupported_tokens == ()


def test_evidence_token_union_across_multiple_bodies() -> None:
    s = score_faithfulness(
        "Cats love quantum fish",
        ["Cats love fish.", "Quantum mechanics is fascinating."],
    )
    assert s.score == pytest.approx(1.0)
