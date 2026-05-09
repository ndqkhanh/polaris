"""Process-reward rubric tests (v2.4 P40)."""
from __future__ import annotations

import pytest

from polaris_skills.auto_creator.process_reward import (
    HierarchicalRetrievalRubric,
    PromiseAndProgressRubric,
    StepRecord,
)


# --- PromiseAndProgressRubric ---------------------------------------------


def test_aligned_promise_and_progress_scores_above_threshold() -> None:
    rubric = PromiseAndProgressRubric()
    trace = [
        StepRecord(
            promise="cross-family adversarial review papers",
            progress="cross-family adversarial review papers retrieved",
        ),
    ]
    # Strong overlap with one extra token in progress; baseline Jaccard
    # caps in the 0.6-0.8 region. The point is *discrimination above
    # the credit threshold* (default 0.2), not hitting 1.0.
    assert rubric.score(trace) > 0.5


def test_misaligned_promise_and_progress_scores_zero() -> None:
    rubric = PromiseAndProgressRubric()
    trace = [
        StepRecord(
            promise="retrieve papers about cross-family adversarial review",
            progress="bought groceries instead",
        ),
    ]
    assert rubric.score(trace) == 0.0


def test_aggregate_is_mean_across_steps() -> None:
    rubric = PromiseAndProgressRubric()
    trace = [
        StepRecord(promise="cross-family review papers",
                   progress="cross-family review papers"),         # perfect match
        StepRecord(promise="extract evidence rows",
                   progress="completely unrelated"),               # zero
    ]
    score = rubric.score(trace)
    # First step 1.0, second 0.0 → mean 0.5.
    assert 0.4 < score < 0.6


def test_empty_trace_returns_zero() -> None:
    assert PromiseAndProgressRubric().score([]) == 0.0


def test_min_alignment_threshold_zero_credits_low_overlap() -> None:
    rubric = PromiseAndProgressRubric()
    trace = [
        StepRecord(promise="retrieve cross-family review papers",
                   progress="something tangentially review related"),
    ]
    above = PromiseAndProgressRubric(min_alignment_for_credit=0.0).score(trace)
    capped = PromiseAndProgressRubric(min_alignment_for_credit=0.5).score(trace)
    assert above > capped


# --- HierarchicalRetrievalRubric ------------------------------------------


def test_hierarchical_weighted_sum_per_layer() -> None:
    rubric = HierarchicalRetrievalRubric()
    trace = [
        StepRecord(promise="cross-family review query decomposition",
                   progress="cross-family review query decomposition",
                   layer="query"),
        StepRecord(promise="cross-family review papers retrieval",
                   progress="cross-family review papers retrieval",
                   layer="retrieval"),
        StepRecord(promise="cross-family review findings synthesis",
                   progress="cross-family review findings synthesis",
                   layer="synthesis"),
    ]
    # All three layers perfectly aligned; weighted sum 0.3 + 0.4 + 0.3 = 1.0.
    score = rubric.score(trace)
    assert score == pytest.approx(1.0)


def test_hierarchical_per_layer_breakdown() -> None:
    rubric = HierarchicalRetrievalRubric()
    trace = [
        StepRecord(promise="decompose cross-family review query",
                   progress="decomposed cross-family review query",
                   layer="query"),
    ]
    per_layer = rubric.per_layer(trace)
    assert per_layer["query"] > 0.0
    assert per_layer["retrieval"] == 0.0
    assert per_layer["synthesis"] == 0.0


def test_hierarchical_zero_when_layers_misaligned() -> None:
    rubric = HierarchicalRetrievalRubric()
    trace = [
        StepRecord(promise="x", progress="completely unrelated tokens",
                   layer="retrieval"),
    ]
    assert rubric.score(trace) == 0.0


# --- BL-PROMOTE-SKILL eval-gate integration --------------------------------


def test_rubric_used_as_promote_gate_criterion() -> None:
    """Auto_creator's eval-gate would reject when score below threshold."""
    rubric = PromiseAndProgressRubric()
    threshold = 0.3
    bad_trace = [
        StepRecord(promise="retrieve cross-family review papers",
                   progress="completely unrelated tokens"),
    ]
    good_trace = [
        StepRecord(promise="retrieve cross-family review papers",
                   progress="retrieved cross-family review papers"),
    ]
    assert rubric.score(bad_trace) < threshold
    assert rubric.score(good_trace) >= threshold
