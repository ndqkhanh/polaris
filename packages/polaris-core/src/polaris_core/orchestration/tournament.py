"""Tournament loop (P32). HypothesisPool / Hypothesis live in ``_types``."""
from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

from ._types import Hypothesis, HypothesisPool
from .debate import Debate, DebateResult
from .elo import EloEntry, EloLedger, k_factor_default, update_elo
from .proximity import schedule_neighbours


@dataclass
class Tournament:
    """Round-driven pairwise tournament with Elo updates persisted to disk."""

    pool: HypothesisPool
    ledger: EloLedger
    debate: Debate

    def top(self, n: int = 5) -> list[tuple[Hypothesis, float]]:
        """Return ``(hypothesis, rating)`` pairs sorted by Elo descending."""
        ranked = sorted(
            ((h, self.ledger.rating(h.hypothesis_id)) for h in self.pool.all()),
            key=lambda r: (-r[1], r[0].hypothesis_id),
        )
        return ranked[:n]

    def run_round(self, *, max_pairs: int | None = None) -> list[DebateResult]:
        """Schedule one round of pairwise debates, update Elo, return results."""
        pairs = schedule_neighbours(self.pool.all())
        if max_pairs is not None:
            pairs = pairs[:max_pairs]
        results: list[DebateResult] = []
        for a, b in pairs:
            result = self.debate.evaluate(a, b)
            results.append(result)
            self._record(result)
        return results

    def _record(self, result: DebateResult) -> None:
        a_before = self.ledger.rating(result.a.hypothesis_id)
        b_before = self.ledger.rating(result.b.hypothesis_id)
        a_after, b_after = update_elo(
            a_before, b_before, score_a=result.score_a, k=k_factor_default(),
        )
        entry = EloEntry(
            debate_id=result.debate_id,
            a_id=result.a.hypothesis_id,
            b_id=result.b.hypothesis_id,
            a_rating_before=a_before,
            b_rating_before=b_before,
            a_rating_after=a_after,
            b_rating_after=b_after,
            score_a=result.score_a,
            judge_family=result.judge_family,
            ts=time.time(),
        )
        self.ledger.append(entry)

    @classmethod
    def at(cls, *, pool: HypothesisPool, ledger_path: Path | str,
           debate: Debate) -> "Tournament":
        return cls(pool=pool, ledger=EloLedger(ledger_path), debate=debate)


__all__ = ["Hypothesis", "HypothesisPool", "Tournament"]
