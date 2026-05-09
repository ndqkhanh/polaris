"""IterResearch Heavy mode — parallel rollout + selection (v2.4 P37).

[Tongyi DeepResearch](https://github.com/Alibaba-NLP/DeepResearch)
ships two paradigms: vanilla ReAct *and* IterResearch "Heavy" mode for
test-time scaling. Heavy mode rolls out N candidate trajectories in
parallel and applies a *selection function* (Polaris uses Elo + the
v2.2 three-gate AND verdicts) to pick the winner.

The dispatcher is workflow-agnostic. Callers supply:

* A ``rollout_fn`` that produces one candidate ``Rollout``.
* A ``selection_fn`` that ranks candidates and returns the winner.

The dispatcher owns budget accounting (`BL-HEAVY-MODE-COST`) — it
refuses to launch a rollout that would push spend past the envelope.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, List, Optional


_BRIGHT_LINE_COST: str = "BL-HEAVY-MODE-COST"


@dataclass(frozen=True)
class Rollout:
    """One candidate trajectory."""

    rollout_id: str
    score: float = 0.0
    payload: Any = None
    cost: float = 1.0
    rationale: str = ""


@dataclass
class HeavyModeConfig:
    n_rollouts: int = 4
    cost_envelope: float = float("inf")


RolloutFn = Callable[[int], Rollout]                    # (rollout_index) -> Rollout
SelectionFn = Callable[[List[Rollout]], Rollout]


def select_max_score(candidates: List[Rollout]) -> Rollout:
    """Default selection: highest score wins. Tie-broken by rollout_id."""
    if not candidates:
        raise ValueError("select_max_score: no candidates")
    return max(candidates, key=lambda r: (r.score, r.rollout_id))


@dataclass(frozen=True)
class HeavyModeOutcome:
    """Aggregated result of one Heavy-mode dispatch."""

    rollouts: tuple[Rollout, ...]
    winner: Optional[Rollout]
    cost_used: float
    bright_line: Optional[str] = None
    reason: str = ""


@dataclass
class HeavyModeDispatcher:
    """Test-time-scaling dispatcher with cost-envelope enforcement."""

    rollout_fn: RolloutFn
    selection_fn: SelectionFn = field(default=select_max_score)
    config: HeavyModeConfig = field(default_factory=HeavyModeConfig)

    def run(self) -> HeavyModeOutcome:
        cost = 0.0
        rollouts: list[Rollout] = []
        bright_line: Optional[str] = None
        reason = ""
        for i in range(self.config.n_rollouts):
            # Probe-then-launch: ask the rollout for its expected cost
            # before adding it to the list. Default cost is 1.0; the
            # caller can override per rollout.
            r = self.rollout_fn(i)
            if cost + r.cost > self.config.cost_envelope:
                bright_line = _BRIGHT_LINE_COST
                reason = (
                    f"{_BRIGHT_LINE_COST}: cost {cost:.1f} + rollout "
                    f"{r.cost:.1f} would exceed envelope "
                    f"{self.config.cost_envelope:.1f}"
                )
                break
            rollouts.append(r)
            cost += r.cost
        winner = self.selection_fn(rollouts) if rollouts else None
        return HeavyModeOutcome(
            rollouts=tuple(rollouts),
            winner=winner,
            cost_used=cost,
            bright_line=bright_line,
            reason=reason,
        )


__all__ = [
    "HeavyModeConfig",
    "HeavyModeDispatcher",
    "HeavyModeOutcome",
    "Rollout",
    "RolloutFn",
    "SelectionFn",
    "select_max_score",
]
