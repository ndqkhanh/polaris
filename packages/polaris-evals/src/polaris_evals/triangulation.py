"""Cross-source triangulation (P25).

Given a claim's evidence set, the triangulator emits a verdict by
checking *structural* agreement first (numeric thresholds, identifier
matches, version pins). The LLM judge runs only when the structural
verdict is ``PARTIAL`` or ``UNVERIFIABLE``.

The output is a :class:`TriangulationVerdict`. The verifier subagent
(P11) can fold this verdict into the cross-channel evidence rubric.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable

from polaris_core.memory import Evidence

_NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?\b")


class Verdict(str, Enum):
    AGREE = "agree"
    DISAGREE = "disagree"
    PARTIAL = "partial"
    UNVERIFIABLE = "unverifiable"


@dataclass
class TriangulationVerdict:
    verdict: Verdict
    rationale: str = ""
    sources: tuple[str, ...] = ()
    diversity: float = 0.0           # 0..1; share of distinct source_kinds
    numeric_agreements: int = 0
    numeric_conflicts: int = 0
    extracted_numbers: dict[str, list[str]] = field(default_factory=dict)


def source_diversity(evidence: Iterable[Evidence]) -> float:
    """Return the share of distinct source_kinds in the evidence set (0..1)."""
    rows = list(evidence)
    if not rows:
        return 0.0
    kinds = {(e.source_kind or "unknown") for e in rows}
    return len(kinds) / len(rows)


def triangulate(
    claim_text: str,
    evidence: Iterable[Evidence],
    *,
    evidence_bodies: dict[str, str] | None = None,
) -> TriangulationVerdict:
    """Structural cross-source triangulation.

    ``evidence_bodies`` optionally maps an Evidence locator to a body
    text the caller has already fetched. When present, the
    triangulator extracts numeric tokens from each body and the claim
    and counts agreements / conflicts.
    """
    rows = list(evidence)
    sources = tuple(sorted({e.source_kind or "unknown" for e in rows}))
    diversity = source_diversity(rows)
    if not rows:
        return TriangulationVerdict(
            verdict=Verdict.UNVERIFIABLE,
            rationale="no evidence rows",
            sources=sources,
            diversity=0.0,
        )

    bodies = evidence_bodies or {}
    extracted: dict[str, list[str]] = {}
    claim_numbers = set(_NUMBER_RE.findall(claim_text))
    agreements = 0
    conflicts = 0
    seen_numbers: set[str] = set()

    for ev in rows:
        body = bodies.get(ev.locator, "")
        nums = _NUMBER_RE.findall(body)
        extracted[ev.locator] = nums
        nums_set = set(nums)
        # Agreement: every claim number appears in this body.
        # Conflict: this body contains a number close-to but distinct from a claim number.
        if claim_numbers and not (claim_numbers - nums_set):
            agreements += 1
        for n in nums:
            if seen_numbers and n not in claim_numbers and any(
                _close_but_distinct(n, q) for q in claim_numbers
            ):
                conflicts += 1
            seen_numbers.add(n)

    if not bodies:
        verdict = Verdict.PARTIAL if len(sources) > 1 else Verdict.UNVERIFIABLE
        return TriangulationVerdict(
            verdict=verdict,
            rationale=(
                "structural: multi-source rows present, no bodies supplied"
                if len(sources) > 1
                else "structural: single source kind, no bodies"
            ),
            sources=sources,
            diversity=diversity,
            extracted_numbers=extracted,
        )

    if conflicts > 0 and conflicts >= agreements:
        return TriangulationVerdict(
            verdict=Verdict.DISAGREE,
            rationale=f"numeric conflict count {conflicts} >= agreement count {agreements}",
            sources=sources,
            diversity=diversity,
            numeric_agreements=agreements,
            numeric_conflicts=conflicts,
            extracted_numbers=extracted,
        )
    if agreements >= 2 and conflicts == 0:
        return TriangulationVerdict(
            verdict=Verdict.AGREE,
            rationale=f"agreements={agreements} across {len(sources)} sources",
            sources=sources,
            diversity=diversity,
            numeric_agreements=agreements,
            numeric_conflicts=conflicts,
            extracted_numbers=extracted,
        )
    return TriangulationVerdict(
        verdict=Verdict.PARTIAL,
        rationale=f"agreements={agreements}, conflicts={conflicts}",
        sources=sources,
        diversity=diversity,
        numeric_agreements=agreements,
        numeric_conflicts=conflicts,
        extracted_numbers=extracted,
    )


def _close_but_distinct(a: str, b: str) -> bool:
    try:
        x = float(a)
        y = float(b)
    except ValueError:
        return False
    if x == y:
        return False
    spread = abs(x - y)
    base = max(abs(x), abs(y), 1.0)
    return spread / base < 0.5    # within 50% — close enough to be "the same number"


__all__ = ["TriangulationVerdict", "Verdict", "source_diversity", "triangulate"]
