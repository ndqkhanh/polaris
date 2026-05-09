"""Faithfulness rubric.

Score: fraction of *content* tokens in the claim text that appear in
the union of evidence token sets. ``content`` here means
non-stopword word tokens (see :mod:`._text`).

Returns a :class:`FaithfulnessScore` carrying the score plus a list of
unsupported tokens — useful for surfacing "this word appears in the
claim but nowhere in evidence" diagnostics in eval reports.

This is a baseline metric. A real implementation should layer NLI, an
LLM-as-judge cross-check, and per-sentence evidence binding. Phase 1g
ships the deterministic baseline; richer rubrics land later.
"""
from __future__ import annotations

from dataclasses import dataclass

from ._text import tokens


@dataclass(frozen=True)
class FaithfulnessScore:
    """One claim's faithfulness assessment."""

    score: float
    supported_tokens: tuple[str, ...]
    unsupported_tokens: tuple[str, ...]


def score_faithfulness(claim_text: str, evidence_texts: list[str]) -> FaithfulnessScore:
    """Score a single claim against its evidence bodies."""
    claim_toks = tokens(claim_text)
    if not claim_toks:
        return FaithfulnessScore(score=0.0, supported_tokens=(), unsupported_tokens=())
    evidence_toks: set[str] = set()
    for body in evidence_texts:
        evidence_toks |= tokens(body)
    supported = claim_toks & evidence_toks
    unsupported = claim_toks - evidence_toks
    score = len(supported) / len(claim_toks)
    return FaithfulnessScore(
        score=score,
        supported_tokens=tuple(sorted(supported)),
        unsupported_tokens=tuple(sorted(unsupported)),
    )


__all__ = ["FaithfulnessScore", "score_faithfulness"]
