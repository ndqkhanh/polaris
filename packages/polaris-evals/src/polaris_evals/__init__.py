"""Polaris evaluation harness — block 17.

Public API:

    from polaris_evals import (
        FaithfulnessScore,
        score_faithfulness,
        ClaimCoverage,
        score_claim_coverage,
        check_cross_model_invariant,
        EvalReport,
        EvalThresholds,
        run_program_evals,
    )

Three checks ship in Phase 1g:

1. **Faithfulness rubric** — does each claim's text appear to be
   supported by its evidence bodies? Bag-of-words baseline; richer
   rubrics later.
2. **Claim coverage** — does the synthesis page reduce to the union of
   emitted claims? High coverage = the synthesis didn't sneak
   un-cited assertions in.
3. **Cross-model invariant** — was every audited claim's verdict
   produced by a reviewer in a different model family than the
   emitter? This is a structural sanity check on the program ledger.

The harness combines them into an :class:`EvalReport` with pass/fail
for each rule against operator-supplied thresholds.
"""
from __future__ import annotations

__version__ = "0.1.0"

from .coverage import ClaimCoverage, score_claim_coverage
from .harness import EvalReport, EvalThresholds, run_program_evals
from .invariants import (
    CrossModelInvariantViolation,
    check_cross_model_invariant,
)
from .rubric import FaithfulnessScore, score_faithfulness
from .triangulation import (
    TriangulationVerdict,
    Verdict,
    source_diversity,
    triangulate,
)

__all__ = [
    "ClaimCoverage",
    "CrossModelInvariantViolation",
    "EvalReport",
    "EvalThresholds",
    "FaithfulnessScore",
    "TriangulationVerdict",
    "Verdict",
    "__version__",
    "check_cross_model_invariant",
    "run_program_evals",
    "score_claim_coverage",
    "score_faithfulness",
    "source_diversity",
    "triangulate",
]
