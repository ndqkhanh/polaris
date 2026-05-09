"""Review skills.

These are pure functions — they read a :class:`Document` and a
:class:`ProgramGraph` / :class:`ProvenanceLedger`, then return a
structured report. They do not write to the program.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from polaris_core.memory import NodeKind, ProgramGraph, ProvenanceLedger
from polaris_evals.coverage import score_claim_coverage

from .documents import Document, render_markdown
from .gates import AnonymityViolation, detect_anonymity_violations


@dataclass(frozen=True)
class AnonymityReport:
    """Outcome of ``review-anonymity``."""

    document_title: str
    violations: tuple[AnonymityViolation, ...]

    @property
    def is_clean(self) -> bool:
        return len(self.violations) == 0


def review_anonymity(
    doc: Document,
    *,
    forbidden_authors: tuple[str, ...] = (),
    forbidden_institutions: tuple[str, ...] = (),
) -> AnonymityReport:
    """Render the document with author block hidden, then scan for leaks."""
    body = render_markdown(doc, anonymise=True)
    violations = detect_anonymity_violations(
        body,
        forbidden_authors=forbidden_authors,
        forbidden_institutions=forbidden_institutions,
    )
    return AnonymityReport(document_title=doc.title, violations=violations)


@dataclass(frozen=True)
class ClaimCoverageReview:
    """Outcome of ``review-claim-coverage``."""

    document_title: str
    cited_claim_ids: tuple[str, ...]
    missing_claim_ids: tuple[str, ...]
    coverage_score: float                 # 0..1, jaccard between body + claims

    @property
    def is_complete(self) -> bool:
        return len(self.missing_claim_ids) == 0


def review_claim_coverage(
    doc: Document, ledger: ProvenanceLedger
) -> ClaimCoverageReview:
    """Verify every emitted claim is referenced by at least one section."""
    cited = set(doc.referenced_claim_ids())
    emitted = {c.claim_id for c in ledger.all()}
    missing = tuple(sorted(emitted - cited))
    body = "\n\n".join(s.body for s in doc.sections)
    score = score_claim_coverage(
        body, [c.text for c in ledger.all() if c.claim_id in cited]
    )
    return ClaimCoverageReview(
        document_title=doc.title,
        cited_claim_ids=tuple(sorted(cited)),
        missing_claim_ids=missing,
        coverage_score=score.score,
    )


@dataclass(frozen=True)
class RelatedWorkReview:
    """Outcome of ``review-related-work``."""

    document_title: str
    cited_keys: tuple[str, ...]
    missing_keys: tuple[str, ...] = field(default_factory=tuple)
    """Citation keys not present as Paper nodes in the program graph."""

    @property
    def is_grounded(self) -> bool:
        return len(self.missing_keys) == 0


def review_related_work(doc: Document, graph: ProgramGraph) -> RelatedWorkReview:
    """Every cited key must correspond to a ``paper`` node in the graph."""
    paper_node_ids = {n.id for n in graph.nodes_of_kind(NodeKind.PAPER)}
    cited = tuple(sorted(set(doc.referenced_citation_keys())))
    missing = tuple(
        sorted({k for k in cited if f"paper:{k}" not in paper_node_ids})
    )
    return RelatedWorkReview(
        document_title=doc.title,
        cited_keys=cited,
        missing_keys=missing,
    )


__all__ = [
    "AnonymityReport",
    "ClaimCoverageReview",
    "RelatedWorkReview",
    "review_anonymity",
    "review_claim_coverage",
    "review_related_work",
]
