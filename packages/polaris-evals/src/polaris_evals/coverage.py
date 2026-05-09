"""Claim coverage — block 17.

Question: does the synthesis page reduce to the emitted claims?

Procedure:

1. Split the synthesis text into sentences.
2. For each sentence, compute Jaccard token overlap against every
   emitted claim.
3. A sentence is "covered" if the max overlap is ≥ ``threshold``.
4. Coverage = covered / total.

A high coverage score means the synthesis didn't sneak in assertions
without provenance.
"""
from __future__ import annotations

from dataclasses import dataclass

from ._text import jaccard, sentences, tokens


@dataclass(frozen=True)
class ClaimCoverage:
    """Outcome of one coverage scoring pass."""

    score: float
    covered_sentences: int
    total_sentences: int
    uncovered_sentences: tuple[str, ...]


def score_claim_coverage(
    synthesis_text: str,
    claims: list[str],
    *,
    threshold: float = 0.2,
) -> ClaimCoverage:
    """Compute coverage of ``synthesis_text`` by ``claims``.

    ``threshold`` is the per-sentence Jaccard overlap above which a
    sentence is considered "covered" by at least one claim. The default
    of 0.2 is intentionally lax for the baseline implementation; a real
    rubric should use sentence-level NLI.
    """
    sents = sentences(synthesis_text)
    if not sents:
        return ClaimCoverage(score=0.0, covered_sentences=0, total_sentences=0, uncovered_sentences=())
    if not claims:
        return ClaimCoverage(
            score=0.0,
            covered_sentences=0,
            total_sentences=len(sents),
            uncovered_sentences=tuple(sents),
        )
    claim_token_sets = [tokens(c) for c in claims]
    covered = 0
    uncovered: list[str] = []
    for sent in sents:
        sent_toks = tokens(sent)
        best = 0.0
        for ctoks in claim_token_sets:
            j = jaccard(sent_toks, ctoks)
            if j > best:
                best = j
        if best >= threshold:
            covered += 1
        else:
            uncovered.append(sent)
    return ClaimCoverage(
        score=covered / len(sents),
        covered_sentences=covered,
        total_sentences=len(sents),
        uncovered_sentences=tuple(uncovered),
    )


__all__ = ["ClaimCoverage", "score_claim_coverage"]
