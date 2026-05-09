"""Biomedical domain shell — block 11."""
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

_PMID_RE = re.compile(r"\bPMID[:\s]?(\d{1,9})\b", re.IGNORECASE)
_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[\w./-]+)\b")
_NCT_RE = re.compile(r"\b(NCT\d{8})\b")


class PHIGate(EthicsGate):
    """Protected Health Information gate (HIPAA-flavoured)."""

    def __init__(self) -> None:
        super().__init__("phi-protected")

    def evaluate(self, payload: dict[str, Any]) -> EthicsCheck:
        contains_phi = bool(payload.get("contains_phi", False))
        deidentified = bool(payload.get("deidentified", False))
        if not contains_phi:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.OK,
                rationale="dataset declares no PHI",
            )
        if not deidentified:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.BLOCK,
                rationale="PHI-bearing dataset must be de-identified before use",
            )
        return EthicsCheck(
            gate_name=self.name,
            verdict=EthicsVerdict.REVIEW,
            rationale="PHI dataset is de-identified; require IRB sign-off id",
        )


class IRBApprovalGate(EthicsGate):
    """Block any cohort use without an IRB approval id."""

    def __init__(self) -> None:
        super().__init__("irb-approval")

    def evaluate(self, payload: dict[str, Any]) -> EthicsCheck:
        cohort = payload.get("cohort_kind", "")
        irb_id = payload.get("irb_approval_id", "")
        if cohort not in {"prospective", "retrospective"}:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.OK,
                rationale="not a human-subjects cohort",
            )
        if not irb_id:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.BLOCK,
                rationale=(
                    "human-subjects cohort requires an IRB approval id "
                    "before any analysis"
                ),
            )
        return EthicsCheck(
            gate_name=self.name,
            verdict=EthicsVerdict.OK,
            rationale=f"IRB approval {irb_id!r} on file",
        )


class BiomedShell(DomainShell):
    name = "biomed"
    source_priority = (
        "pubmed",
        "biorxiv",
        "openalex",
        "crossref",
        "arxiv",
    )

    @property
    def description(self) -> str:
        return "Biomedical research (clinical trials, cohorts, omics, IRB)"

    @property
    def evidence_specs(self) -> tuple[EvidenceSpec, ...]:
        return (
            EvidenceSpec(kind="clinical_trial", description="A trial registered on ClinicalTrials.gov."),
            EvidenceSpec(kind="patient_cohort", description="A patient-level cohort dataset."),
            EvidenceSpec(kind="biological_assay", description="A wet-lab assay output."),
            EvidenceSpec(kind="gene_dataset", description="A gene-expression / sequencing dataset."),
            EvidenceSpec(kind="paper", description="A biomedical paper (PubMed / DOI / arXiv-bio)."),
        )

    @property
    def citation_styles(self) -> tuple[CitationStyle, ...]:
        return (
            CitationStyle(name="pubmed", pattern=_PMID_RE, canonical_format="PMID:1234567"),
            CitationStyle(name="doi", pattern=_DOI_RE, canonical_format="10.xxxx/abc"),
            CitationStyle(name="nct", pattern=_NCT_RE, canonical_format="NCT12345678"),
        )

    @property
    def ethics_gates(self) -> tuple[EthicsGate, ...]:
        return (PHIGate(), IRBApprovalGate())


BIOMED_SHELL = BiomedShell()


__all__ = ["BIOMED_SHELL", "BiomedShell", "IRBApprovalGate", "PHIGate"]
