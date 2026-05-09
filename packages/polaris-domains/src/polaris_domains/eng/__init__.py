"""Engineering domain shell — block 11."""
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

_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[\w./-]+)\b")
_ARXIV_RE = re.compile(r"\b(?:arXiv:)?(\d{4}\.\d{4,5}(?:v\d+)?)\b", re.IGNORECASE)
_IEEE_RE = re.compile(r"\bIEEE-(\d{6,9})\b", re.IGNORECASE)
_ACM_RE = re.compile(r"\bACM[:\s](\d{6,10})\b", re.IGNORECASE)


class ArtefactSafetyGate(EthicsGate):
    """Refuse artefacts without recorded safety review."""

    def __init__(self) -> None:
        super().__init__("artefact-safety")

    def evaluate(self, payload: dict[str, Any]) -> EthicsCheck:
        kind = payload.get("artefact_kind", "")
        safety_review = payload.get("safety_review_id", "")
        if kind not in {"prototype", "production"}:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.OK,
                rationale="not a deployable artefact",
            )
        if not safety_review:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.BLOCK,
                rationale=(
                    "deployable artefact requires safety_review_id "
                    "before production deploy"
                ),
            )
        return EthicsCheck(
            gate_name=self.name,
            verdict=EthicsVerdict.OK,
            rationale=f"safety review {safety_review!r} on file",
        )


class EngineeringShell(DomainShell):
    name = "eng"
    source_priority = (
        "github",
        "openalex",
        "crossref",
        "huggingface",
        "arxiv",
    )

    @property
    def description(self) -> str:
        return "Engineering (prototypes, simulations, benchmarks, deploys)"

    @property
    def evidence_specs(self) -> tuple[EvidenceSpec, ...]:
        return (
            EvidenceSpec(kind="prototype", description="A built / printed prototype."),
            EvidenceSpec(kind="simulation", description="A numerical simulation result."),
            EvidenceSpec(kind="benchmark", description="One row of a benchmark suite."),
            EvidenceSpec(kind="dataset", description="An engineering dataset (CAD / sensor)."),
            EvidenceSpec(kind="paper", description="An engineering paper (DOI / arXiv-eess / IEEE / ACM)."),
        )

    @property
    def citation_styles(self) -> tuple[CitationStyle, ...]:
        return (
            CitationStyle(name="doi", pattern=_DOI_RE, canonical_format="10.xxxx/abc"),
            CitationStyle(name="arxiv", pattern=_ARXIV_RE, canonical_format="arXiv:1234.5678"),
            CitationStyle(name="ieee", pattern=_IEEE_RE, canonical_format="IEEE-1234567"),
            CitationStyle(name="acm", pattern=_ACM_RE, canonical_format="ACM:1234567"),
        )

    @property
    def ethics_gates(self) -> tuple[EthicsGate, ...]:
        return (ArtefactSafetyGate(),)


ENG_SHELL = EngineeringShell()


__all__ = ["ENG_SHELL", "ArtefactSafetyGate", "EngineeringShell"]
