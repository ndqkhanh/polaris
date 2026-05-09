"""Budget alert checker — fires BL-SPEND-OVER when needed.

Wraps :class:`BudgetTracker` so the daemon's idle tick can call
:func:`check_budget` and decide whether to escalate via the bridge.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from polaris_core.permissions import (
    ActionKind,
    PermissionBridge,
    PermissionDecision,
    ResearchAction,
)

from .budget import BudgetCap, BudgetTracker


@dataclass(frozen=True)
class BudgetAlert:
    """One alert verdict from :func:`check_budget`."""

    fraction_consumed: float
    total_usd: float
    cap_usd: float
    threshold_hit: bool          # at or above warn threshold
    over_cap: bool               # already exceeded the cap
    bridge_decision: PermissionDecision | None = None


def check_budget(
    program_dir: Path | str,
    cap: BudgetCap,
    *,
    bridge: PermissionBridge | None = None,
) -> BudgetAlert:
    """Inspect the program's cost ledger; optionally escalate via bridge."""
    tracker = BudgetTracker(program_dir)
    fraction = tracker.fraction_consumed(cap)
    over = tracker.total_usd() > cap.total_usd
    threshold_hit = tracker.at_warn_threshold(cap)
    decision: PermissionDecision | None = None
    if over and bridge is not None:
        decision = bridge.decide(
            ResearchAction(
                kind=ActionKind.BUDGET_OVER,
                summary=(
                    f"program consumed ${tracker.total_usd():.4f} "
                    f"(cap ${cap.total_usd:.2f}); request top-up or stop"
                ),
                target=str(program_dir),
                metadata={
                    "total_usd": tracker.total_usd(),
                    "cap_usd": cap.total_usd,
                },
            )
        )
    return BudgetAlert(
        fraction_consumed=fraction,
        total_usd=tracker.total_usd(),
        cap_usd=cap.total_usd,
        threshold_hit=threshold_hit,
        over_cap=over,
        bridge_decision=decision,
    )


__all__ = ["BudgetAlert", "check_budget"]
