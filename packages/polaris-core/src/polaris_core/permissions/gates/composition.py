"""Three-gate AND composition for v2.2 P29.

The v2.2 plan §3 invariant 11 says: every claim passes ClaimGate AND
AttributionAlignmentGate AND TriangulationGate. ``gate_chain`` builds
that composition with explicit short-circuit semantics — the first
failing gate wins, and the verdict carries enough structured data for
the provenance ledger to record *which* gate tripped and why.

ClaimGate's "evidence row exists" check is the precondition: the chain
short-circuits before touching attribution / triangulation when the
claim has no evidence at all.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from ...memory.provenance import Evidence
from .attribution import AttributionAlignmentGate, AttributionVerdict
from .triangulation import TriangulationGate, TriangulationVerdict


@dataclass(frozen=True)
class GateChainVerdict:
    """Aggregated verdict across the three gates."""

    ok: bool
    failing_gate: str | None
    bright_line: str | None
    reason: str
    attribution: AttributionVerdict | None
    triangulation: TriangulationVerdict | None
    speculative: bool = False


@dataclass
class _ChainRunner:
    attribution: AttributionAlignmentGate
    triangulation: TriangulationGate

    def evaluate(
        self,
        claim_text: str,
        evidence: Sequence[Evidence],
        *,
        passage_texts: dict[str, str] | None = None,
        alternatives: Sequence[str] | None = None,
    ) -> GateChainVerdict:
        # ClaimGate-equivalent precondition: at least one evidence row.
        if not evidence:
            return GateChainVerdict(
                ok=False,
                failing_gate="ClaimGate",
                bright_line="BL-CLAIM-NO-EVIDENCE",
                reason="BL-CLAIM-NO-EVIDENCE: claim has no evidence rows",
                attribution=None,
                triangulation=None,
            )

        attribution = self.attribution.evaluate(
            claim_text,
            evidence,
            passage_texts=passage_texts,
            alternatives=alternatives,
        )
        if not attribution.ok:
            return GateChainVerdict(
                ok=False,
                failing_gate="AttributionAlignmentGate",
                bright_line=attribution.bright_line,
                reason=attribution.reason,
                attribution=attribution,
                triangulation=None,
            )

        triangulation = self.triangulation.evaluate(claim_text, evidence)
        if not triangulation.ok:
            return GateChainVerdict(
                ok=False,
                failing_gate="TriangulationGate",
                bright_line=triangulation.bright_line,
                reason=triangulation.reason,
                attribution=attribution,
                triangulation=triangulation,
            )
        return GateChainVerdict(
            ok=True,
            failing_gate=None,
            bright_line=None,
            reason="gate-chain: ok",
            attribution=attribution,
            triangulation=triangulation,
            speculative=triangulation.speculative,
        )


def gate_chain(
    *,
    attribution: AttributionAlignmentGate | None = None,
    triangulation: TriangulationGate | None = None,
) -> _ChainRunner:
    """Build a chain runner. Defaults are dependency-free."""
    return _ChainRunner(
        attribution=attribution or AttributionAlignmentGate(),
        triangulation=triangulation or TriangulationGate(),
    )


__all__ = ["GateChainVerdict", "gate_chain"]
