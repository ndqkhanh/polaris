"""Novelty scorer — cheap fast-slot filter.

The scorer's only job is *de-duplication* and *coarse relevance*. We
do not run an LLM here. Anything that survives this filter goes to
``idea-triage`` (smart-slot) for the real novelty / feasibility /
impact pass.

Scoring is the size of the intersection between the watched
program's keyword set and the hit's title + summary, normalised by
the keyword count.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from .targets import WatchHit

_WORD_RE = re.compile(r"[a-z][a-z0-9-]+")


def _tokens(text: str) -> set[str]:
    return set(_WORD_RE.findall(text.lower()))


@dataclass
class NoveltyScorer:
    """Fast-slot dedupe + coarse-relevance scorer."""

    keywords: tuple[str, ...] = ()
    min_relevance: float = 0.05

    def filter(self, hits: Iterable[WatchHit], *, already_seen: Iterable[str]) -> list[WatchHit]:
        seen_ids = set(already_seen)
        kw = {k.lower() for k in self.keywords if isinstance(k, str)}
        out: list[WatchHit] = []
        for h in hits:
            if h.target_id in seen_ids:
                continue
            if kw:
                tokens = _tokens(h.title) | _tokens(h.summary)
                if not tokens:
                    continue
                rel = len(kw & tokens) / max(len(kw), 1)
                if rel < self.min_relevance:
                    continue
            out.append(h)
        return out


__all__ = ["NoveltyScorer"]
