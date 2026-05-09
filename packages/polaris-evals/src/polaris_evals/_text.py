"""Tiny text utilities shared by the rubric + coverage scorers.

The faithfulness baseline is bag-of-words overlap; better rubrics (NLI,
LLM-as-judge) plug in later. Keeping the baseline pure-stdlib avoids a
hidden NLP dep and gives deterministic numbers for tests.
"""
from __future__ import annotations

import re

_TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]*")
_SENT_RE = re.compile(r"(?<=[.!?])\s+|\n")

# Stopwords kept tiny on purpose — the goal is to drop the most common
# function words that drive false-positive overlap, not to do real NLP.
_STOPWORDS: frozenset[str] = frozenset(
    {
        "the", "a", "an", "of", "in", "on", "and", "or", "to", "for",
        "with", "by", "from", "as", "is", "are", "was", "were", "be",
        "been", "being", "this", "that", "these", "those", "it", "its",
        "at", "but", "so", "if", "than", "then", "we", "they", "their",
        "our", "your", "you", "i", "me", "my", "us", "he", "she", "him",
        "her", "his", "hers", "ours", "yours", "theirs",
    }
)


def tokens(text: str) -> set[str]:
    """Return a set of lowercased non-stopword word-shaped tokens."""
    return {
        m.group(0).lower()
        for m in _TOKEN_RE.finditer(text)
        if m.group(0).lower() not in _STOPWORDS
    }


def sentences(text: str) -> list[str]:
    """Naive sentence splitter — good enough for the coverage metric."""
    out: list[str] = []
    for s in _SENT_RE.split(text):
        s = s.strip()
        if s:
            out.append(s)
    return out


def jaccard(a: set[str], b: set[str]) -> float:
    """Jaccard similarity ``|a & b| / |a | b|``; returns 0.0 if both empty."""
    if not a and not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


__all__ = ["jaccard", "sentences", "tokens"]
