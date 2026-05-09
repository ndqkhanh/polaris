"""Content-level gates for drafts.

These are not bright lines on actions — they are gates on artefacts.
``AnonymityGate`` blocks a review-track draft that leaks identifying
information. ``EmbargoGate`` blocks a draft that cites material the
program is still under embargo for.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from polaris_domains.base import EthicsCheck, EthicsGate, EthicsVerdict

_GITHUB_RE = re.compile(r"\bhttps?://(?:www\.)?github\.com/[\w./_-]+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_ORCID_RE = re.compile(r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b")
_INSTITUTION_KEYWORDS: frozenset[str] = frozenset(
    {"university", "institute", "labs", "laboratory", "corporation"}
)


@dataclass(frozen=True)
class AnonymityViolation:
    """One leak detected in a draft."""

    kind: str
    snippet: str
    rationale: str


def detect_anonymity_violations(
    text: str,
    *,
    forbidden_authors: tuple[str, ...] = (),
    forbidden_institutions: tuple[str, ...] = (),
) -> tuple[AnonymityViolation, ...]:
    """Scan ``text`` for review-anonymity violations.

    ``forbidden_authors`` and ``forbidden_institutions`` are
    case-insensitive substrings that must not appear in a blind draft.
    """
    out: list[AnonymityViolation] = []
    for match in _GITHUB_RE.finditer(text):
        out.append(
            AnonymityViolation(
                kind="github_url",
                snippet=match.group(0),
                rationale="GitHub URL identifies authors; remove for blind review.",
            )
        )
    for match in _EMAIL_RE.finditer(text):
        out.append(
            AnonymityViolation(
                kind="email_address",
                snippet=match.group(0),
                rationale="Email address identifies the author.",
            )
        )
    for match in _ORCID_RE.finditer(text):
        out.append(
            AnonymityViolation(
                kind="orcid",
                snippet=match.group(0),
                rationale="ORCID identifier names the author.",
            )
        )
    lower = text.lower()
    for name in forbidden_authors:
        if name.strip() and name.lower() in lower:
            out.append(
                AnonymityViolation(
                    kind="author_name",
                    snippet=name,
                    rationale=f"Author {name!r} explicitly forbidden in blind draft.",
                )
            )
    for inst in forbidden_institutions:
        if inst.strip() and inst.lower() in lower:
            out.append(
                AnonymityViolation(
                    kind="institution_name",
                    snippet=inst,
                    rationale=(
                        f"Institution {inst!r} explicitly forbidden "
                        "in blind draft."
                    ),
                )
            )
    # Generic institution keywords combined with capitalised words → review only.
    for kw in _INSTITUTION_KEYWORDS:
        if kw in lower:
            out.append(
                AnonymityViolation(
                    kind="institution_keyword",
                    snippet=kw,
                    rationale=(
                        f"Generic institution keyword {kw!r} detected; "
                        "double-check author affiliation isn't leaked."
                    ),
                )
            )
            break  # one report is enough
    return tuple(out)


class AnonymityGate(EthicsGate):
    """EthicsGate wrapper around :func:`detect_anonymity_violations`."""

    def __init__(
        self,
        *,
        forbidden_authors: tuple[str, ...] = (),
        forbidden_institutions: tuple[str, ...] = (),
    ) -> None:
        super().__init__("draft-anonymity")
        self._authors = forbidden_authors
        self._institutions = forbidden_institutions

    def evaluate(self, payload: dict) -> EthicsCheck:
        text = str(payload.get("text", ""))
        violations = detect_anonymity_violations(
            text,
            forbidden_authors=self._authors,
            forbidden_institutions=self._institutions,
        )
        if not violations:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.OK,
                rationale="no anonymity violations detected",
            )
        # Hard violations block; institution-keyword-only is REVIEW.
        kinds = {v.kind for v in violations}
        if kinds == {"institution_keyword"}:
            verdict = EthicsVerdict.REVIEW
        else:
            verdict = EthicsVerdict.BLOCK
        return EthicsCheck(
            gate_name=self.name,
            verdict=verdict,
            rationale=(
                f"{len(violations)} anonymity violations: "
                f"{sorted({v.kind for v in violations})}"
            ),
            metadata={"violations": [v.kind for v in violations]},
        )


@dataclass(frozen=True)
class EmbargoMaterial:
    """One artefact under embargo for the program."""

    citation_key: str
    embargo_until_iso: str
    rationale: str = ""


@dataclass(frozen=True)
class EmbargoReport:
    """Per-document embargo evaluation."""

    cleared: tuple[str, ...] = field(default_factory=tuple)
    blocked: tuple[EmbargoMaterial, ...] = field(default_factory=tuple)


class EmbargoGate(EthicsGate):
    """Block any document that cites still-embargoed material.

    Payload contract: ``{"citation_keys": tuple[str], "now_iso": str}``.
    The set of currently-embargoed materials is configured at gate
    construction time.
    """

    def __init__(self, embargoed: tuple[EmbargoMaterial, ...]) -> None:
        super().__init__("embargo")
        self._embargoed = embargoed

    def evaluate(self, payload: dict) -> EthicsCheck:
        cited = set(payload.get("citation_keys", ()))
        now_iso = str(payload.get("now_iso", ""))
        blocked: list[EmbargoMaterial] = []
        for mat in self._embargoed:
            if mat.citation_key in cited and now_iso < mat.embargo_until_iso:
                blocked.append(mat)
        if not blocked:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.OK,
                rationale="all citations cleared the embargo wall",
            )
        return EthicsCheck(
            gate_name=self.name,
            verdict=EthicsVerdict.BLOCK,
            rationale=(
                f"{len(blocked)} citations still under embargo: "
                f"{sorted(m.citation_key for m in blocked)}"
            ),
            metadata={"blocked": [m.citation_key for m in blocked]},
        )


__all__ = [
    "AnonymityGate",
    "AnonymityViolation",
    "EmbargoGate",
    "EmbargoMaterial",
    "EmbargoReport",
    "detect_anonymity_violations",
]
