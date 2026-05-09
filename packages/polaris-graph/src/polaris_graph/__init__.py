"""Polaris citation-graph substrate (P22) + author/lab memory (P27).

v0.2.0 ships:

- :mod:`polaris_graph.backbone` — OpenAlex Work-by-id + S2 overlay.
- :mod:`polaris_graph.walk` — citation walks with a hard ``WalkBudget``.
- :mod:`polaris_graph.fingerprint` — author / venue prints used by the
  novelty scorer (P4 ``idea-triage`` extension).
- :mod:`polaris_graph.authors` — ORCID-shaped author records, name
  disambiguation, dedupe.
- :mod:`polaris_graph.institutions` — ROR-shaped institutions.
- :mod:`polaris_graph.funders` — Crossref Funder Registry shape + COI
  detection.
"""
from __future__ import annotations

from .authors import AuthorDeduper, AuthorRecord, AuthorStore, dedupe_author_names
from .backbone import GraphBackbone, OpenAlexBackbone, S2Overlay
from .fingerprint import AuthorFingerprint, VenueFingerprint, build_author_fingerprint
from .funders import Funder, FundingLink, FundingRegistry
from .institutions import Institution, InstitutionStore
from .walk import WalkBudget, WalkResult, citation_walk

__version__ = "0.2.0"
__all__ = [
    "AuthorDeduper",
    "AuthorFingerprint",
    "AuthorRecord",
    "AuthorStore",
    "Funder",
    "FundingLink",
    "FundingRegistry",
    "GraphBackbone",
    "Institution",
    "InstitutionStore",
    "OpenAlexBackbone",
    "S2Overlay",
    "VenueFingerprint",
    "WalkBudget",
    "WalkResult",
    "__version__",
    "build_author_fingerprint",
    "citation_walk",
    "dedupe_author_names",
]
