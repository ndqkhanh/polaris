"""Meta-review agent + threshold-tuple BL gates (P32).

Bright-line gates in v2.2 accept a ``GateThreshold(elo_min,
evidence_count_min)`` so wet-lab / submission gates fire only on
hypotheses that won at least N debates AND carry N evidence rows.
Default tuples preserve v1 behaviour exactly:
``GateThreshold(elo_min=None, evidence_count_min=None)`` always
matches.

The :class:`MetaReview` agent surfaces the top-Elo hypothesis to HITL
when it crosses a configured threshold; pure data — no side effects.
"""
from __future__ import annotations

from dataclasses import dataclass

from ._types import Hypothesis


_BRIGHT_LINE_PROMOTE: str = "BL-TOURNAMENT-PROMOTE"


@dataclass(frozen=True)
class GateThreshold:
    """Tuple-form bright-line gate threshold.

    ``elo_min=None`` means "no Elo requirement"; ditto for
    ``evidence_count_min``. Both unset → gate matches every
    hypothesis (preserving v1 single-pass behaviour).
    """

    elo_min: float | None = None
    evidence_count_min: int | None = None


def evaluate_threshold(
    hypothesis: Hypothesis,
    *,
    rating: float,
    threshold: GateThreshold,
) -> tuple[bool, str]:
    """Return ``(crossed, reason)``.

    Crossed = both thresholds satisfied (None → satisfied).
    """
    if threshold.elo_min is not None and rating < threshold.elo_min:
        return False, (
            f"{_BRIGHT_LINE_PROMOTE}: elo={rating:.1f} below threshold "
            f"{threshold.elo_min}"
        )
    have_ev = len(hypothesis.evidence_ids)
    if threshold.evidence_count_min is not None and have_ev < threshold.evidence_count_min:
        return False, (
            f"{_BRIGHT_LINE_PROMOTE}: evidence_count={have_ev} below "
            f"threshold {threshold.evidence_count_min}"
        )
    return True, "threshold-crossed"


@dataclass
class MetaReview:
    """Surface the top-Elo entry once it crosses the gate threshold."""

    threshold: GateThreshold

    def surface(
        self,
        ranked: list[tuple[Hypothesis, float]],
    ) -> tuple[Hypothesis, float, str] | None:
        """Return the highest-Elo entry that crosses the threshold, else None."""
        for hypothesis, rating in ranked:
            ok, reason = evaluate_threshold(
                hypothesis, rating=rating, threshold=self.threshold,
            )
            if ok:
                return hypothesis, rating, reason
        return None


__all__ = ["GateThreshold", "MetaReview", "evaluate_threshold"]
