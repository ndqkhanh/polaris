"""Combined evaluation harness — block 17.

``run_program_evals`` reads a program directory, finds:

- The provenance ledger (every emitted claim).
- The wiki (synthesis + summary pages).

…and produces an :class:`EvalReport` with per-metric pass/fail against
operator-supplied :class:`EvalThresholds`.

Faithfulness binds each claim to its evidence using the evidence
``locator`` (graph node id), not the model's free-text. The evidence
body is recovered from the wiki's per-paper summary or, if absent, from
a caller-supplied ``evidence_loader`` (used in tests with the
``LiteratureCorpus``).
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from polaris_core.memory import Claim, ProvenanceLedger, ResearchWiki

from .coverage import ClaimCoverage, score_claim_coverage
from .invariants import InvariantReport, check_cross_model_invariant
from .rubric import FaithfulnessScore, score_faithfulness


@dataclass(frozen=True)
class EvalThresholds:
    """Operator-supplied pass thresholds."""

    min_faithfulness: float = 0.5
    min_coverage: float = 0.5
    require_invariant: bool = True


@dataclass
class EvalReport:
    """Combined report with per-metric pass/fail."""

    program_dir: Path
    thresholds: EvalThresholds
    faithfulness: dict[str, FaithfulnessScore] = field(default_factory=dict)
    coverage: ClaimCoverage | None = None
    invariant: InvariantReport | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def faithfulness_pass(self) -> bool:
        if not self.faithfulness:
            return False
        return all(
            s.score >= self.thresholds.min_faithfulness
            for s in self.faithfulness.values()
        )

    @property
    def coverage_pass(self) -> bool:
        if self.coverage is None:
            return False
        return self.coverage.score >= self.thresholds.min_coverage

    @property
    def invariant_pass(self) -> bool:
        if not self.thresholds.require_invariant:
            return True
        return self.invariant is not None and self.invariant.passed

    @property
    def all_pass(self) -> bool:
        return self.faithfulness_pass and self.coverage_pass and self.invariant_pass


EvidenceLoader = Callable[[str], str]
"""Maps an evidence ``locator`` (e.g. ``"paper:rag-001"``) to its body."""


def run_program_evals(
    program_dir: Path | str,
    *,
    thresholds: EvalThresholds | None = None,
    model_family_index: dict[str, str] | None = None,
    evidence_loader: EvidenceLoader | None = None,
    synthesis_slug_prefix: str = "synthesis",
) -> EvalReport:
    """Run faithfulness + coverage + invariant against a program dir."""
    program_dir = Path(program_dir)
    thresholds = thresholds or EvalThresholds()
    ledger = ProvenanceLedger(program_dir)
    wiki = ResearchWiki(program_dir)

    report = EvalReport(program_dir=program_dir, thresholds=thresholds)

    # --- faithfulness per claim --------------------------------------
    for claim in ledger.all():
        evidence_texts = list(_load_evidence_texts(claim, wiki, evidence_loader))
        if not evidence_texts:
            report.notes.append(
                f"claim {claim.claim_id!r}: no evidence texts loadable; "
                "scoring 0"
            )
        report.faithfulness[claim.claim_id] = score_faithfulness(
            claim.text, evidence_texts
        )

    # --- coverage of synthesis page(s) by emitted claims --------------
    synthesis_pages = [
        wiki.read(slug)
        for slug in wiki.slugs()
        if slug.startswith(synthesis_slug_prefix)
    ]
    claim_texts = [c.text for c in ledger.all()]
    if synthesis_pages:
        # Concatenate every synthesis page body so multi-section
        # syntheses are covered together.
        joined = "\n\n".join(p.body for p in synthesis_pages)
        report.coverage = score_claim_coverage(joined, claim_texts)
    else:
        report.notes.append(
            f"no wiki page starting with {synthesis_slug_prefix!r}; "
            "coverage skipped"
        )

    # --- cross-model invariant ---------------------------------------
    if model_family_index is not None:
        report.invariant = check_cross_model_invariant(
            program_dir, model_family_index=model_family_index
        )
    else:
        report.notes.append(
            "no model_family_index supplied; invariant check skipped"
        )

    return report


def _load_evidence_texts(
    claim: Claim,
    wiki: ResearchWiki,
    loader: EvidenceLoader | None,
):
    for ev in claim.evidence:
        if loader is not None:
            text = loader(ev.locator)
            if text:
                yield text
                continue
        # Fallback: try wiki page named after the locator suffix.
        if ev.locator.startswith("paper:"):
            tail = ev.locator.split(":", 1)[1]
            for slug in wiki.slugs():
                if tail in slug or slug.endswith(tail):
                    yield wiki.read(slug).body
                    break


__all__ = ["EvalReport", "EvalThresholds", "EvidenceLoader", "run_program_evals"]
