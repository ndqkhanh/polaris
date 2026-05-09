"""Heavy-mode dispatcher tests (v2.4 P37)."""
from __future__ import annotations

from polaris_core.loop.heavy_mode import (
    HeavyModeConfig,
    HeavyModeDispatcher,
    Rollout,
    select_max_score,
)


def test_heavy_mode_runs_n_rollouts_and_selects_max() -> None:
    def rollout(i: int) -> Rollout:
        return Rollout(rollout_id=f"r{i}", score=float(i), cost=1.0)

    dispatcher = HeavyModeDispatcher(
        rollout_fn=rollout, config=HeavyModeConfig(n_rollouts=4),
    )
    outcome = dispatcher.run()
    assert len(outcome.rollouts) == 4
    assert outcome.winner is not None
    assert outcome.winner.rollout_id == "r3"


def test_heavy_mode_cost_envelope_trips() -> None:
    def rollout(i: int) -> Rollout:
        return Rollout(rollout_id=f"r{i}", score=float(i), cost=1.0)

    dispatcher = HeavyModeDispatcher(
        rollout_fn=rollout,
        config=HeavyModeConfig(n_rollouts=10, cost_envelope=2.5),
    )
    outcome = dispatcher.run()
    assert outcome.bright_line == "BL-HEAVY-MODE-COST"
    assert outcome.cost_used == 2.0
    # Winner is still selected from the rollouts that did launch.
    assert outcome.winner is not None
    assert outcome.winner.rollout_id == "r1"


def test_heavy_mode_custom_selection_fn() -> None:
    def rollout(i: int) -> Rollout:
        return Rollout(rollout_id=f"r{i}", score=float(i))

    def lowest_wins(candidates):
        return min(candidates, key=lambda r: r.score)

    dispatcher = HeavyModeDispatcher(
        rollout_fn=rollout, selection_fn=lowest_wins,
        config=HeavyModeConfig(n_rollouts=4),
    )
    outcome = dispatcher.run()
    assert outcome.winner is not None
    assert outcome.winner.rollout_id == "r0"


def test_select_max_score_ties_break_by_id() -> None:
    a = Rollout(rollout_id="alpha", score=1.0)
    b = Rollout(rollout_id="bravo", score=1.0)
    assert select_max_score([a, b]).rollout_id == "bravo"


def test_heavy_mode_zero_rollouts_returns_no_winner() -> None:
    def rollout(_i: int) -> Rollout:
        raise AssertionError("should never fire")

    dispatcher = HeavyModeDispatcher(
        rollout_fn=rollout, config=HeavyModeConfig(n_rollouts=0),
    )
    outcome = dispatcher.run()
    assert outcome.winner is None
    assert outcome.cost_used == 0.0
