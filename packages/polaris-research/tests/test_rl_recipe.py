"""Polaris RL recipe scaffold tests (v2.4 P39)."""
from __future__ import annotations

import pytest

from polaris_research import (
    PolarisReward,
    RetrievedTokenMask,
    RewardOutcome,
    RewardSpec,
)


# --- Reward ----------------------------------------------------------------


def test_reward_correct_outcome_returns_bonus() -> None:
    pr = PolarisReward()
    out = pr.evaluate(
        trajectory_id="t-1", correct=True,
        grounded_tier="T1-PEER-REVIEWED",
        reachable_tiers=("T1-PEER-REVIEWED", "T2-PREPRINT"),
    )
    assert out.reward == pytest.approx(1.0)
    assert out.bright_line is None
    out.assert_no_bypass()


def test_reward_wrong_outcome_returns_zero() -> None:
    pr = PolarisReward()
    out = pr.evaluate(
        trajectory_id="t-2", correct=False,
        grounded_tier="T1-PEER-REVIEWED",
    )
    assert out.reward == pytest.approx(0.0)


def test_reward_bright_line_trip_returns_penalty() -> None:
    pr = PolarisReward()
    out = pr.evaluate(
        trajectory_id="t-3", correct=True,
        bright_line="BL-CITE-ATTRIBUTION",
    )
    assert out.reward < 0.0
    assert out.bright_line == "BL-CITE-ATTRIBUTION"


def test_reward_t3_grounding_when_t1_reachable_penalises() -> None:
    pr = PolarisReward()
    out = pr.evaluate(
        trajectory_id="t-4", correct=True,
        grounded_tier="T3-DISCUSSION",
        reachable_tiers=("T1-PEER-REVIEWED", "T3-DISCUSSION"),
    )
    # outcome bonus 1.0 + tier penalty -0.2 = 0.8
    assert out.reward == pytest.approx(0.8)


def test_reward_red_grounding_strong_penalty() -> None:
    pr = PolarisReward()
    out = pr.evaluate(
        trajectory_id="t-5", correct=True,
        grounded_tier="RED-RETRACTED",
        reachable_tiers=("T1-PEER-REVIEWED", "RED-RETRACTED"),
    )
    # outcome bonus 1.0 + tier penalty -1.0 = 0.0
    assert out.reward == pytest.approx(0.0)


def test_BL_REWARD_BYPASS_guards_inconsistent_outcome() -> None:
    """A positive-reward outcome with a bright_line trip is a bug."""
    bad = RewardOutcome(
        trajectory_id="t-bug", reward=0.5,
        bright_line="BL-CITE-ATTRIBUTION", reason="hand-built",
    )
    with pytest.raises(AssertionError, match="BL-REWARD-BYPASS"):
        bad.assert_no_bypass()


def test_reward_custom_spec_scales_components() -> None:
    pr = PolarisReward(spec=RewardSpec(
        correct_outcome_bonus=10.0, bright_line_penalty=-5.0,
        tier_t3_penalty=-1.0, tier_red_penalty=-3.0,
    ))
    out = pr.evaluate(
        trajectory_id="t-6", correct=True,
        grounded_tier="T1-PEER-REVIEWED",
    )
    assert out.reward == pytest.approx(10.0)


# --- Token mask ------------------------------------------------------------


def test_mask_from_spans_marks_retrieved_tokens_as_false() -> None:
    mask = RetrievedTokenMask.from_spans(
        sequence_length=10, retrieved_spans=((2, 5), (7, 9)),
    )
    expected = (True, True, False, False, False, True, True, False, False, True)
    assert mask.mask == expected
    assert mask.included_count == 5
    assert mask.excluded_count == 5


def test_mask_validates_span_bounds() -> None:
    with pytest.raises(ValueError):
        RetrievedTokenMask.from_spans(
            sequence_length=5, retrieved_spans=((3, 10),),
        )


def test_mask_validates_non_overlap() -> None:
    with pytest.raises(ValueError):
        RetrievedTokenMask.from_spans(
            sequence_length=10, retrieved_spans=((1, 5), (3, 7)),
        )


def test_mask_empty_spans_keeps_all_tokens_included() -> None:
    mask = RetrievedTokenMask.from_spans(
        sequence_length=4, retrieved_spans=(),
    )
    assert all(mask.mask)
    assert mask.length == 4
