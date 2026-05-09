"""Canonical Work record + source kind taxonomy.

Every paper-shaped result the federation layer produces is normalised
into a :class:`Work`. The federation router dedupes across sources by
joining on canonical IDs in priority order: DOI > arxiv_id > S2 id >
OpenAlex id.

``SOURCE_KINDS`` is the closed set of source labels used in
``Evidence.source_kind`` (polaris-core). Adding a new source kind is
intentional: it requires updating both this taxonomy and the trust
tiering system (P24).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# Closed taxonomy. Keep alphabetical; mirror in polaris-trust when adding.
SOURCE_KINDS: tuple[str, ...] = (
    "arxiv",
    "biorxiv",
    "crossref",
    "github",
    "huggingface",
    "injected",        # in-memory corpus injected by tests / users
    "openalex",
    "openscholar",     # AI2/UW 45M-paper datastore (P30; arXiv 2411.14199)
    "pubmed",
    "semantic_scholar",
    "web_search",
)


@dataclass(frozen=True)
class Work:
    """One scholarly work, normalised across sources.

    The ``canonical_id`` is whichever stable id the work has, picked in
    priority order: DOI > arXiv id > Semantic Scholar > OpenAlex >
    source-prefixed fallback. Different sources may return the same
    Work; the router dedupes by canonical_id.
    """

    canonical_id: str
    title: str
    authors: tuple[str, ...] = ()
    year: int | None = None
    venue: str = ""
    abstract: str = ""

    doi: str = ""
    arxiv_id: str = ""
    s2_id: str = ""
    openalex_id: str = ""

    # Source label set by the server returning the row. The router fills
    # ``source_kind`` from the registry; servers populate ``source_url``.
    source_kind: str = ""
    source_url: str = ""
    raw: dict[str, Any] = field(default_factory=dict, compare=False, hash=False)

    @staticmethod
    def derive_canonical_id(
        *,
        doi: str = "",
        arxiv_id: str = "",
        s2_id: str = "",
        openalex_id: str = "",
        fallback: str = "",
    ) -> str:
        """Pick the best available canonical id."""
        if doi:
            return f"doi:{doi.lower().lstrip('https://doi.org/').lstrip('http://doi.org/')}"
        if arxiv_id:
            return f"arxiv:{arxiv_id}"
        if s2_id:
            return f"s2:{s2_id}"
        if openalex_id:
            return f"openalex:{openalex_id.lower()}"
        if fallback:
            return fallback
        raise ValueError("Work.derive_canonical_id: no id provided")

    def to_json(self) -> dict[str, Any]:
        return {
            "canonical_id": self.canonical_id,
            "title": self.title,
            "authors": list(self.authors),
            "year": self.year,
            "venue": self.venue,
            "abstract": self.abstract,
            "doi": self.doi,
            "arxiv_id": self.arxiv_id,
            "s2_id": self.s2_id,
            "openalex_id": self.openalex_id,
            "source_kind": self.source_kind,
            "source_url": self.source_url,
        }


__all__ = ["SOURCE_KINDS", "Work"]
