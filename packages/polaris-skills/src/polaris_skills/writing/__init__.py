"""Writing primitives shared by the draft / review / submission skills.

A ``Document`` is a thin in-memory representation of an academic-style
artefact: ordered sections, citations, frontmatter. The drafting
skills assemble one and the review skills inspect it.

The submission skills consume a finished ``Document`` and dispatch via
the bright-line surface (``PUBLISH_PREPRINT`` / ``PUBLISH_VENUE``).
"""
from __future__ import annotations

from .documents import (
    Citation,
    Document,
    DocumentSection,
    render_markdown,
)
from .gates import (
    AnonymityGate,
    EmbargoGate,
    EmbargoMaterial,
    detect_anonymity_violations,
)
from .review import (
    ClaimCoverageReview,
    RelatedWorkReview,
    review_anonymity,
    review_claim_coverage,
    review_related_work,
)

__all__ = [
    "AnonymityGate",
    "Citation",
    "ClaimCoverageReview",
    "Document",
    "DocumentSection",
    "EmbargoGate",
    "EmbargoMaterial",
    "RelatedWorkReview",
    "detect_anonymity_violations",
    "render_markdown",
    "review_anonymity",
    "review_claim_coverage",
    "review_related_work",
]
