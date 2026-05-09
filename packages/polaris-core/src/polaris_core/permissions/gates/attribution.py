"""AttributionAlignmentGate — CiteGuard-style claim/evidence alignment.

CiteGuard ([arXiv 2510.17853](https://arxiv.org/abs/2510.17853))
reframes citation evaluation as *attribution alignment*: would a human
author cite this exact source for *this exact sentence*? The paper's
load-bearing finding is that LLM-as-judge gets 16-17% recall while
retrieval-grounded validation reaches 68.1% (human ceiling 69.2%).

This gate ships the retrieval-grounded variant. The default scoring
function is dependency-free (Jaccard over content tokens); LLM-backed
implementations override ``_score`` without changing the public
surface. The gate refuses a claim when:

1. Every evidence row's alignment is below ``min_alignment``, **and**
2. *No* alternative passage in the retrieved-set has a higher score
   than the cited rows. (When a stronger alternative *does* exist, the
   gate refuses harder — the citation is misattributed, not just
   weakly aligned.)

Returns ``BL-CITE-ATTRIBUTION`` in the verdict reason on rejection.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, Sequence

from ...memory.provenance import Evidence


_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z\-']{3,}")     # 4+ chars; drops 'the', 'and', 'via'
_DEFAULT_MIN_ALIGNMENT: float = 0.3
_BRIGHT_LINE_CODE: str = "BL-CITE-ATTRIBUTION"


@dataclass(frozen=True)
class AttributionVerdict:
    """Outcome of one ``AttributionAlignmentGate.evaluate`` call."""

    ok: bool
    best_score: float
    cited_scores: tuple[float, ...]
    alternative_scores: tuple[float, ...]
    reason: str
    bright_line: str | None = None


@dataclass
class AttributionAlignmentGate:
    """Score every cited row vs. the claim; trip on misattribution."""

    min_alignment: float = _DEFAULT_MIN_ALIGNMENT

    # Optional alternative-pool resolver. When the runtime can supply a
    # set of passages the *cited* rows might have come from instead,
    # the gate compares the cited score against the alternatives' top
    # score — a strictly higher alternative is the misattribution
    # signal. When no resolver is supplied, the gate falls back to the
    # cited-only check.
    alternative_resolver: object | None = field(default=None, repr=False)

    def evaluate(
        self,
        claim_text: str,
        evidence: Sequence[Evidence],
        *,
        passage_texts: dict[str, str] | None = None,
        alternatives: Sequence[str] | None = None,
    ) -> AttributionVerdict:
        """Evaluate one claim against its cited evidence rows.

        ``passage_texts`` is an optional ``{evidence.locator: passage}``
        map letting callers supply the source text directly (the
        Evidence row's ``note`` is used otherwise). ``alternatives`` is
        the list of competing-passage texts the gate scores against.
        """
        if not evidence:
            return AttributionVerdict(
                ok=False,
                best_score=0.0,
                cited_scores=(),
                alternative_scores=(),
                reason=f"{_BRIGHT_LINE_CODE}: no evidence rows on claim",
                bright_line=_BRIGHT_LINE_CODE,
            )
        cited_scores = tuple(
            self._score(claim_text, self._passage_for(e, passage_texts))
            for e in evidence
        )
        alt_scores = tuple(
            self._score(claim_text, alt) for alt in (alternatives or ())
        )
        best_cited = max(cited_scores) if cited_scores else 0.0
        best_alt = max(alt_scores) if alt_scores else 0.0

        if best_cited >= self.min_alignment and best_cited >= best_alt:
            return AttributionVerdict(
                ok=True,
                best_score=best_cited,
                cited_scores=cited_scores,
                alternative_scores=alt_scores,
                reason=f"attribution-gate: ok (best={best_cited:.2f})",
            )
        if best_alt > best_cited:
            return AttributionVerdict(
                ok=False,
                best_score=best_cited,
                cited_scores=cited_scores,
                alternative_scores=alt_scores,
                reason=(
                    f"{_BRIGHT_LINE_CODE}: cited alignment {best_cited:.2f} "
                    f"< alternative alignment {best_alt:.2f}; misattributed"
                ),
                bright_line=_BRIGHT_LINE_CODE,
            )
        return AttributionVerdict(
            ok=False,
            best_score=best_cited,
            cited_scores=cited_scores,
            alternative_scores=alt_scores,
            reason=(
                f"{_BRIGHT_LINE_CODE}: best cited alignment {best_cited:.2f} "
                f"< threshold {self.min_alignment:.2f}"
            ),
            bright_line=_BRIGHT_LINE_CODE,
        )

    # --- subclass hooks ------------------------------------------------

    def _score(self, claim_text: str, passage_text: str) -> float:
        """Default Jaccard over content tokens. LLM-backed override here."""
        a = _content_tokens(claim_text)
        b = _content_tokens(passage_text)
        if not a or not b:
            return 0.0
        return len(a & b) / len(a | b)

    def _passage_for(
        self,
        evidence: Evidence,
        passage_texts: dict[str, str] | None,
    ) -> str:
        if passage_texts and evidence.locator in passage_texts:
            return passage_texts[evidence.locator]
        return evidence.note or evidence.locator


def _content_tokens(text: str) -> set[str]:
    """Lowercase + plural-collapse Jaccard tokens.

    A trailing single ``s`` is stripped when the token is longer than
    four characters and does not end in ``ss`` — handles the most
    common morphology (``transformers`` ↔ ``transformer``,
    ``computes`` ↔ ``compute``) without a stemmer dependency.
    """
    raw = {tok.lower() for tok in _TOKEN_RE.findall(text or "")}
    return {_collapse_plural(t) for t in raw}


def _collapse_plural(token: str) -> str:
    if len(token) > 4 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


__all__ = ["AttributionAlignmentGate", "AttributionVerdict"]
