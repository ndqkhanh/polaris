"""FACT axis scorer (P31).

DRB's FACT axis combines *citation trustworthiness* with *factual
abundance*. The Polaris implementation reuses ``polaris-evals``'
faithfulness scorer for per-claim alignment and a tier-weighted
abundance term so trust-tiered citations beat un-tiered ones at equal
volume.

FACT_score = alpha * mean(faithfulness) + (1 - alpha) * tier_quality

where ``tier_quality`` is a weighted average of the citation tiers:
T1=1.0, T2=0.7, T3=0.4, RED=0.0, legacy=0.5.
"""
from __future__ import annotations

from dataclasses import dataclass

from ...rubric import score_faithfulness


_TIER_WEIGHTS: dict[str, float] = {
    "T1-PEER-REVIEWED": 1.0,
    "T1-PREPRINT-VERIFIED": 1.0,
    "T2-PREPRINT": 0.7,
    "T2-CODE-RELEASE": 0.7,
    "T3-DISCUSSION": 0.4,
    "T3-CLAIM-WITHOUT-EVIDENCE": 0.4,
    "RED-RETRACTED": 0.0,
    "RED-PREDATORY": 0.0,
    "legacy": 0.5,
}


@dataclass(frozen=True)
class FactScore:
    """Per-task FACT outcome."""

    task_id: str
    faithfulness: float
    tier_quality: float
    overall: float
    citation_count: int
    reason: str = ""


@dataclass
class FactScorer:
    """Combine faithfulness + tier-weighted citation quality."""

    alpha: float = 0.6

    def evaluate(
        self,
        *,
        task_id: str,
        claims: list[tuple[str, list[str]]],   # [(claim_text, [evidence_text, ...]), ...]
        citation_tiers: list[str],
    ) -> FactScore:
        if not claims:
            return FactScore(
                task_id=task_id,
                faithfulness=0.0,
                tier_quality=0.0,
                overall=0.0,
                citation_count=0,
                reason="fact: no claims",
            )
        per_claim_scores = [
            score_faithfulness(claim, evidence).score
            for claim, evidence in claims
        ]
        mean_faith = sum(per_claim_scores) / len(per_claim_scores)
        if citation_tiers:
            tier_quality = (
                sum(_TIER_WEIGHTS.get(t, 0.5) for t in citation_tiers)
                / len(citation_tiers)
            )
        else:
            tier_quality = 0.0
        overall = self.alpha * mean_faith + (1.0 - self.alpha) * tier_quality
        return FactScore(
            task_id=task_id,
            faithfulness=mean_faith,
            tier_quality=tier_quality,
            overall=overall,
            citation_count=len(citation_tiers),
            reason=(
                f"fact: faith={mean_faith:.3f} tier={tier_quality:.3f} "
                f"alpha={self.alpha:.2f}"
            ),
        )


__all__ = ["FactScore", "FactScorer"]
