"""Physics domain shell — block 11."""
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

_INSPIRE_RE = re.compile(r"\bINSPIRE-HEP[:\s]?(\d{1,9})\b", re.IGNORECASE)
_ARXIV_RE = re.compile(r"\b(?:arXiv:)?(\d{4}\.\d{4,5}(?:v\d+)?)\b", re.IGNORECASE)
_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[\w./-]+)\b")


class SimulationDeterminismGate(EthicsGate):
    """Refuse simulation evidence without a recorded random seed."""

    def __init__(self) -> None:
        super().__init__("simulation-determinism")

    def evaluate(self, payload: dict[str, Any]) -> EthicsCheck:
        evidence_kind = payload.get("evidence_kind", "")
        seed = payload.get("seed", None)
        if evidence_kind != "simulation":
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.OK,
                rationale="not a simulation",
            )
        if seed is None or seed == "":
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.BLOCK,
                rationale="simulation evidence requires a recorded random seed",
            )
        return EthicsCheck(
            gate_name=self.name,
            verdict=EthicsVerdict.OK,
            rationale=f"simulation seed {seed!r} on file",
        )


class PhysicsShell(DomainShell):
    name = "physics"
    source_priority = (
        "arxiv",
        "openalex",
        "crossref",
    )

    @property
    def description(self) -> str:
        return "Physics (experiments, simulations, instrument runs)"

    @property
    def evidence_specs(self) -> tuple[EvidenceSpec, ...]:
        return (
            EvidenceSpec(kind="experiment", description="A physical experiment record."),
            EvidenceSpec(kind="simulation", description="A numerical / monte-carlo simulation."),
            EvidenceSpec(kind="instrument_run", description="One run on a shared instrument (e.g. beamtime)."),
            EvidenceSpec(kind="dataset", description="A physics dataset (e.g. event-level parquet)."),
            EvidenceSpec(kind="paper", description="A physics paper (arXiv / INSPIRE-HEP)."),
        )

    @property
    def citation_styles(self) -> tuple[CitationStyle, ...]:
        return (
            CitationStyle(name="arxiv", pattern=_ARXIV_RE, canonical_format="arXiv:1234.5678"),
            CitationStyle(name="inspire", pattern=_INSPIRE_RE, canonical_format="INSPIRE-HEP:1234567"),
            CitationStyle(name="doi", pattern=_DOI_RE, canonical_format="10.xxxx/abc"),
        )

    @property
    def ethics_gates(self) -> tuple[EthicsGate, ...]:
        return (SimulationDeterminismGate(),)


PHYSICS_SHELL = PhysicsShell()


__all__ = ["PHYSICS_SHELL", "PhysicsShell", "SimulationDeterminismGate"]
