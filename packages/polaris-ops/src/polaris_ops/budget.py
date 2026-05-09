"""Budget tracker — block 15 partial.

Reads the per-session ``cost.jsonl`` (written by ``polaris_core.observability.CostLedger``)
and exposes:

- ``total_usd()`` — running cost
- ``remaining_usd(cap)`` — distance to the cap
- ``tier_breakdown()`` — fast/smart split
- ``would_exceed(amount)`` — predict whether one more call breaks the cap

The tracker does not enforce — that's the bridge's job (``BL-SPEND-OVER``
fires through the Permission Bridge with ``ActionKind.BUDGET_OVER``).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from polaris_core.observability import CostLedger


@dataclass(frozen=True)
class BudgetCap:
    """Operator-supplied cost ceiling."""

    total_usd: float
    warn_at_pct: float = 0.8       # emit warning when this fraction reached


class BudgetTracker:
    """Lightweight roll-up over a session's cost ledger."""

    def __init__(self, session_dir: Path | str) -> None:
        self._dir = Path(session_dir)
        self._ledger = CostLedger.load(self._dir)

    def reload(self) -> None:
        """Re-read the ledger from disk (call between turns)."""
        self._ledger = CostLedger.load(self._dir)

    def total_usd(self) -> float:
        return self._ledger.total_usd()

    def remaining_usd(self, cap: BudgetCap) -> float:
        return cap.total_usd - self.total_usd()

    def fraction_consumed(self, cap: BudgetCap) -> float:
        if cap.total_usd <= 0:
            return 1.0
        return min(1.0, self.total_usd() / cap.total_usd)

    def tier_breakdown(self) -> dict[str, float]:
        out: dict[str, float] = {}
        for entry in self._ledger.entries():
            out[entry.tier] = out.get(entry.tier, 0.0) + entry.cost_usd
        return out

    def family_breakdown(self) -> dict[str, float]:
        out: dict[str, float] = {}
        for entry in self._ledger.entries():
            out[entry.family] = out.get(entry.family, 0.0) + entry.cost_usd
        return out

    def would_exceed(self, additional_usd: float, cap: BudgetCap) -> bool:
        return (self.total_usd() + additional_usd) > cap.total_usd

    def at_warn_threshold(self, cap: BudgetCap) -> bool:
        return self.fraction_consumed(cap) >= cap.warn_at_pct


__all__ = ["BudgetCap", "BudgetTracker"]
