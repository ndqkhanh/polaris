"""Author / venue fingerprints for novelty scoring.

A *fingerprint* is a compact summary of an entity's published output
that a fast-slot novelty scorer can compare against in O(1):

- :class:`AuthorFingerprint` — name + topic vector + venue histogram +
  output volume + recency.
- :class:`VenueFingerprint` — name + tier + topic vector + h5 index.

The compact form is computed from a list of Works the caller has
already fetched (e.g. via :func:`citation_walk`); we don't fetch
inside the fingerprint module.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable

from polaris_mcp.schema import Work

_WORD_RE = re.compile(r"[a-z][a-z0-9-]+")


def _tokens(text: str) -> list[str]:
    return _WORD_RE.findall(text.lower())


@dataclass(frozen=True)
class AuthorFingerprint:
    name: str
    topic_terms: tuple[str, ...] = ()
    venue_counts: tuple[tuple[str, int], ...] = ()
    output_volume: int = 0
    earliest_year: int | None = None
    latest_year: int | None = None

    def overlap_score(self, query_terms: Iterable[str]) -> float:
        """Jaccard-style overlap between this author's topic terms and a query."""
        if not self.topic_terms:
            return 0.0
        a = set(self.topic_terms)
        b = {t.lower() for t in query_terms if isinstance(t, str)}
        if not b:
            return 0.0
        inter = len(a & b)
        union = len(a | b) or 1
        return inter / union


@dataclass(frozen=True)
class VenueFingerprint:
    name: str
    topic_terms: tuple[str, ...] = ()
    output_volume: int = 0


def build_author_fingerprint(name: str, works: Iterable[Work], *, top_k: int = 30) -> AuthorFingerprint:
    """Construct an :class:`AuthorFingerprint` from a list of the author's Works.

    The caller is responsible for filtering ``works`` to those actually
    authored by ``name`` (we trust the input — disambiguation lives in
    :mod:`polaris_graph.authors.dedupe`).
    """
    works_list = list(works)
    if not works_list:
        return AuthorFingerprint(name=name)
    term_counter: Counter = Counter()
    venue_counter: Counter = Counter()
    years: list[int] = []
    for w in works_list:
        for tok in _tokens(w.title):
            if len(tok) > 2:
                term_counter[tok] += 1
        for tok in _tokens(w.abstract):
            if len(tok) > 2:
                term_counter[tok] += 1
        if w.venue:
            venue_counter[w.venue] += 1
        if isinstance(w.year, int):
            years.append(w.year)
    top_terms = tuple(t for t, _ in term_counter.most_common(top_k))
    venues = tuple(sorted(venue_counter.items(), key=lambda kv: (-kv[1], kv[0])))
    return AuthorFingerprint(
        name=name,
        topic_terms=top_terms,
        venue_counts=venues,
        output_volume=len(works_list),
        earliest_year=min(years) if years else None,
        latest_year=max(years) if years else None,
    )


__all__ = ["AuthorFingerprint", "VenueFingerprint", "build_author_fingerprint"]
