"""Mathematics domain shell — block 11."""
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

_MR_RE = re.compile(r"\bMR(\d{6,8})\b")
_ZBL_RE = re.compile(r"\bZbl\s?(\d{4}\.\d{4,6})\b")
_ARXIV_RE = re.compile(r"\b(?:arXiv:)?(\d{4}\.\d{4,5}(?:v\d+)?)\b", re.IGNORECASE)
_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[\w./-]+)\b")


class ProofImportClosureGate(EthicsGate):
    """Block claims with imports that aren't already in the program graph.

    Payload: ``{"used_imports": list[str], "graph_imports": list[str]}``.
    """

    def __init__(self) -> None:
        super().__init__("proof-import-closure")

    def evaluate(self, payload: dict[str, Any]) -> EthicsCheck:
        used = set(map(str, payload.get("used_imports", [])))
        avail = set(map(str, payload.get("graph_imports", [])))
        missing = sorted(used - avail)
        if missing:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.BLOCK,
                rationale=(
                    f"proof imports not in graph closure: {missing[:5]}..."
                ),
                metadata={"missing": missing},
            )
        return EthicsCheck(
            gate_name=self.name,
            verdict=EthicsVerdict.OK,
            rationale="all proof imports closed in graph",
        )


class MathShell(DomainShell):
    name = "math"
    source_priority = (
        "arxiv",
        "openalex",
        "crossref",
    )

    @property
    def description(self) -> str:
        return "Pure / applied math (theorems, proofs, lemmas)"

    @property
    def evidence_specs(self) -> tuple[EvidenceSpec, ...]:
        return (
            EvidenceSpec(kind="theorem", description="A formal theorem statement.", require_hash=False),
            EvidenceSpec(kind="proof", description="A worked proof (textual or formalised).", require_hash=False),
            EvidenceSpec(kind="lemma", description="A supporting lemma.", require_hash=False),
            EvidenceSpec(kind="conjecture", description="An unproven conjecture cited as motivation.", require_hash=False),
            EvidenceSpec(kind="paper", description="A math paper (arXiv / MathSciNet / zbMATH)."),
        )

    @property
    def citation_styles(self) -> tuple[CitationStyle, ...]:
        # Order matters: prefix-anchored styles (MR, Zbl, DOI) take precedence
        # over arXiv to avoid the bare-numeric regex stealing matches.
        return (
            CitationStyle(name="mathscinet", pattern=_MR_RE, canonical_format="MR1234567"),
            CitationStyle(name="zbmath", pattern=_ZBL_RE, canonical_format="Zbl 1234.5678"),
            CitationStyle(name="doi", pattern=_DOI_RE, canonical_format="10.xxxx/abc"),
            CitationStyle(name="arxiv", pattern=_ARXIV_RE, canonical_format="arXiv:1234.5678"),
        )

    @property
    def ethics_gates(self) -> tuple[EthicsGate, ...]:
        return (ProofImportClosureGate(),)


MATH_SHELL = MathShell()


__all__ = ["MATH_SHELL", "MathShell", "ProofImportClosureGate"]
