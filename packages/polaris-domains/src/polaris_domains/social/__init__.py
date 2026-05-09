"""Social science domain shell — block 11."""
from __future__ import annotations

import re
from typing import Any

from ..base import (
    CitationStyle,
    DomainShell,
    EthicsCheck,
    EthicsGate,
    EthicsVerdict,
    EvidenceSpec,
)

_SSRN_RE = re.compile(r"\bSSRN[:\s]?(\d{6,10})\b", re.IGNORECASE)
_NBER_RE = re.compile(r"\bNBER[:\s]?(w\d{4,6})\b", re.IGNORECASE)
_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[\w./-]+)\b")


class InformedConsentGate(EthicsGate):
    """Refuse human-subject evidence without an informed-consent record."""

    def __init__(self) -> None:
        super().__init__("informed-consent")

    def evaluate(self, payload: dict[str, Any]) -> EthicsCheck:
        is_human = bool(payload.get("human_subjects", False))
        consent = payload.get("consent_record_id", "")
        if not is_human:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.OK,
                rationale="not a human-subjects study",
            )
        if not consent:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.BLOCK,
                rationale="human-subjects study requires consent_record_id",
            )
        return EthicsCheck(
            gate_name=self.name,
            verdict=EthicsVerdict.OK,
            rationale=f"consent record {consent!r} on file",
        )


class SocialShell(DomainShell):
    name = "social"
    source_priority = (
        "openalex",
        "crossref",
        "arxiv",
    )

    @property
    def description(self) -> str:
        return "Social science (surveys, interviews, observational studies)"

    @property
    def evidence_specs(self) -> tuple[EvidenceSpec, ...]:
        return (
            EvidenceSpec(kind="survey", description="A survey instrument + response set."),
            EvidenceSpec(kind="interview", description="An interview transcript."),
            EvidenceSpec(kind="observational_study", description="An observational study record."),
            EvidenceSpec(kind="dataset", description="A social-science dataset."),
            EvidenceSpec(kind="paper", description="A social-science paper (DOI / SSRN / NBER)."),
        )

    @property
    def citation_styles(self) -> tuple[CitationStyle, ...]:
        return (
            CitationStyle(name="doi", pattern=_DOI_RE, canonical_format="10.xxxx/abc"),
            CitationStyle(name="ssrn", pattern=_SSRN_RE, canonical_format="SSRN:1234567"),
            CitationStyle(name="nber", pattern=_NBER_RE, canonical_format="NBER:w12345"),
        )

    @property
    def ethics_gates(self) -> tuple[EthicsGate, ...]:
        return (InformedConsentGate(),)


SOCIAL_SHELL = SocialShell()


__all__ = ["SOCIAL_SHELL", "InformedConsentGate", "SocialShell"]
