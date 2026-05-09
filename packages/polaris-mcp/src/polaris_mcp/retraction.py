"""Retraction precondition for the federation cache (v2.2 P29).

The JMIR 2026 audit (e88766) confirmed that major AI research tools
cite retracted papers without warning, even when explicitly asked.
The fix is structural: retraction-awareness must be a *retrieval-side*
gate, not an LLM prompt. This module wraps every cache write with a
check against the local Retraction-Watch index — a retracted DOI
*cannot* enter ``~/.polaris/cache/`` without an explicit
``include_retracted=True`` HITL bypass.

``RED-RETRACTED`` is promoted from a tier label (``polaris-trust``) to
a *hard precondition* on the federation cache: the call site refuses
the cache write before the body bytes are hashed.

Bright-line: ``BL-RETRACTED-FETCH``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

# polaris-trust is a sibling package; the import lives lazy/inline in
# the constructor to keep import order tolerant for partial installs.
# RetractionWatchDB is the load-bearing dependency.


_BRIGHT_LINE_CODE: str = "BL-RETRACTED-FETCH"


class RetractedFetchRefused(RuntimeError):
    """Raised when ``check_or_raise`` blocks a retracted-DOI fetch."""

    def __init__(self, doi: str, reason: str) -> None:
        super().__init__(reason)
        self.doi = doi
        self.bright_line = _BRIGHT_LINE_CODE


@dataclass(frozen=True)
class RetractionDecision:
    """Outcome of one ``RetractionPrecondition.check`` call."""

    ok: bool
    doi: str
    bright_line: str | None
    reason: str
    retraction_record: object | None = None


@dataclass
class RetractionPrecondition:
    """Veto for cache writes whose DOI is in the Retraction-Watch index.

    The retraction database is shared with ``polaris-trust``; this
    class only owns the *enforcement* side. Refresh of the index
    happens via the daemon's housekeeping cycle; this class is a
    pure read.
    """

    db: object                            # RetractionWatchDB; duck-typed
    include_retracted: bool = False       # explicit HITL bypass

    def check(self, doi: str) -> RetractionDecision:
        """Return a structured decision; never raises."""
        if not doi:
            return RetractionDecision(
                ok=True, doi=doi, bright_line=None,
                reason="retraction-precondition: no doi to check",
            )
        is_retracted = bool(self.db.is_retracted(doi))
        if not is_retracted:
            return RetractionDecision(
                ok=True, doi=doi, bright_line=None,
                reason="retraction-precondition: not retracted",
            )
        if self.include_retracted:
            record = self.db.get(doi) if hasattr(self.db, "get") else None
            return RetractionDecision(
                ok=True, doi=doi, bright_line=_BRIGHT_LINE_CODE,
                reason=(
                    f"{_BRIGHT_LINE_CODE}: retracted-DOI fetch admitted via "
                    "explicit HITL bypass (include_retracted=True)"
                ),
                retraction_record=record,
            )
        record = self.db.get(doi) if hasattr(self.db, "get") else None
        return RetractionDecision(
            ok=False, doi=doi, bright_line=_BRIGHT_LINE_CODE,
            reason=(
                f"{_BRIGHT_LINE_CODE}: refused fetch of retracted DOI "
                f"{doi!r}; pass include_retracted=True only with HITL "
                "approval"
            ),
            retraction_record=record,
        )

    def check_or_raise(self, doi: str) -> RetractionDecision:
        """Same as ``check`` but raises ``RetractedFetchRefused`` on veto."""
        decision = self.check(doi)
        if not decision.ok:
            raise RetractedFetchRefused(doi=doi, reason=decision.reason)
        return decision

    def filter(self, dois: Iterable[str]) -> tuple[list[str], list[RetractionDecision]]:
        """Partition ``dois`` into (admitted, refused).

        Useful when batch-checking the output of a federation router.
        """
        admitted: list[str] = []
        refused: list[RetractionDecision] = []
        for doi in dois:
            decision = self.check(doi)
            if decision.ok:
                admitted.append(doi)
            else:
                refused.append(decision)
        return admitted, refused


__all__ = [
    "RetractedFetchRefused",
    "RetractionDecision",
    "RetractionPrecondition",
]
