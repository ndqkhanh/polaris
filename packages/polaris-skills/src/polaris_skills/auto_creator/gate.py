"""Held-out eval gate for auto-proposed skills.

Promotion is bright-lined; the gate gives the human a structured
rationale to accept / reject. The gate combines:

- **Coverage delta** — does the proposed skill cover ≥ ``coverage_floor``
  fraction of the historical pattern's claims?
- **Faithfulness floor** — does the held-out claim sample score
  ≥ ``faithfulness_floor`` against the supporting evidence?
- **Cross-model invariant** — every reviewed claim must have come from
  a reviewer in a different model family.

Only candidates passing all three may be promoted.
"""
from __future__ import annotations

from dataclasses import dataclass

from polaris_evals.coverage import score_claim_coverage
from polaris_evals.rubric import score_faithfulness

from .candidate import CandidateSkill


@dataclass(frozen=True)
class HeldOutResult:
    """Outcome of one eval pass."""

    candidate_name: str
    coverage_score: float
    faithfulness_score: float
    invariant_violations: int
    pass_: bool

    @property
    def status(self) -> str:
        return "pass" if self.pass_ else "fail"


@dataclass
class HeldOutEval:
    """Evaluator with operator-tunable thresholds."""

    coverage_floor: float = 0.6
    faithfulness_floor: float = 0.6
    require_cross_model: bool = True


def eval_candidate(
    candidate: CandidateSkill,
    *,
    held_out_synthesis: str,
    held_out_claims: list[dict],   # each: {"text": ..., "evidence": [...]}
    audited_claims: list[dict],     # each: {"emitter": id, "reviewer": id, "verdict": "supported"}
    family_of: dict[str, str],      # model_id → family
    config: HeldOutEval | None = None,
) -> HeldOutResult:
    cfg = config or HeldOutEval()
    cov = score_claim_coverage(
        held_out_synthesis, [c["text"] for c in held_out_claims]
    )
    faith_scores: list[float] = []
    for c in held_out_claims:
        evidence_texts = [str(ev) for ev in c.get("evidence", [])]
        faith_scores.append(
            score_faithfulness(c["text"], evidence_texts).score
        )
    faith_avg = sum(faith_scores) / len(faith_scores) if faith_scores else 0.0
    invariant_violations = 0
    for c in audited_claims:
        emitter_fam = family_of.get(str(c.get("emitter", "")), "unknown")
        reviewer_fam = family_of.get(str(c.get("reviewer", "")), "unknown")
        if (
            emitter_fam == "unknown"
            or reviewer_fam == "unknown"
            or emitter_fam == reviewer_fam
        ):
            invariant_violations += 1
    pass_ = (
        cov.score >= cfg.coverage_floor
        and faith_avg >= cfg.faithfulness_floor
        and (invariant_violations == 0 if cfg.require_cross_model else True)
    )
    return HeldOutResult(
        candidate_name=candidate.name,
        coverage_score=cov.score,
        faithfulness_score=faith_avg,
        invariant_violations=invariant_violations,
        pass_=pass_,
    )


__all__ = ["HeldOutEval", "HeldOutResult", "eval_candidate"]
