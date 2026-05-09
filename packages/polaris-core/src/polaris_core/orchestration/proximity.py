"""Proximity scheduler — pair near-neighbours so Tournament debates are useful.

The Co-Scientist paper notes that pairing far-apart hypotheses wastes
compute: the winner is obvious. The Proximity agent clusters the pool
and prefers in-cluster pairs. This module implements a deterministic
token-overlap-based proximity score.
"""
from __future__ import annotations

import re
from typing import Sequence

from ._types import Hypothesis


_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z\-']{3,}")


def schedule_neighbours(
    hypotheses: Sequence[Hypothesis],
    *,
    max_pairs_per_hypothesis: int = 1,
) -> list[tuple[Hypothesis, Hypothesis]]:
    """Schedule pairwise debates by content-token proximity.

    For each hypothesis, find its top ``max_pairs_per_hypothesis``
    nearest neighbours by Jaccard overlap on claim tokens. Return a
    deduplicated list of ``(a, b)`` pairs sorted by descending overlap.
    """
    indexed = list(hypotheses)
    if len(indexed) < 2:
        return []
    sims: list[tuple[float, Hypothesis, Hypothesis]] = []
    seen: set[frozenset[str]] = set()
    for i, a in enumerate(indexed):
        a_tokens = _content_tokens(a.claim)
        for b in indexed[i + 1:]:
            b_tokens = _content_tokens(b.claim)
            score = _jaccard(a_tokens, b_tokens)
            key = frozenset({a.hypothesis_id, b.hypothesis_id})
            if key in seen:
                continue
            seen.add(key)
            sims.append((score, a, b))
    sims.sort(key=lambda r: (-r[0], r[1].hypothesis_id, r[2].hypothesis_id))
    pairs: list[tuple[Hypothesis, Hypothesis]] = []
    counts: dict[str, int] = {}
    for score, a, b in sims:
        if counts.get(a.hypothesis_id, 0) >= max_pairs_per_hypothesis:
            continue
        if counts.get(b.hypothesis_id, 0) >= max_pairs_per_hypothesis:
            continue
        pairs.append((a, b))
        counts[a.hypothesis_id] = counts.get(a.hypothesis_id, 0) + 1
        counts[b.hypothesis_id] = counts.get(b.hypothesis_id, 0) + 1
    return pairs


def _content_tokens(text: str) -> set[str]:
    return {t.lower() for t in _TOKEN_RE.findall(text or "")}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


__all__ = ["schedule_neighbours"]
