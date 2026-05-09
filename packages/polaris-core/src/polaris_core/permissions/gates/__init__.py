"""Two-axis evidence gates (v2.2 P29).

The 2025-2026 deep-research literature has converged on a *two-axis*
evidence test that augments Polaris's existing ClaimGate:

* **Attribution alignment** ([CiteGuard, arXiv 2510.17853](https://arxiv.org/abs/2510.17853))
  — does the cited row actually support *this* sentence, or is there a
  stronger alternative in the retrieved set?
* **Inter-source agreement** ([Contradiction-to-Consensus, arXiv 2602.18693](https://arxiv.org/abs/2602.18693))
  — do *multiple* federated source kinds agree on the claim, or does
  the evidence cross a contradiction?

The JMIR 2026 audit (e88766) confirms a third axis: retraction
awareness must be a *retrieval-side* gate, not an LLM prompt. The
retraction precondition lives in ``polaris_mcp.retraction``; the gates
here run *after* fetch and *before* claim emission.

Usage::

    from polaris_core.permissions.gates import (
        AttributionAlignmentGate,
        TriangulationGate,
        gate_chain,
    )

    chain = gate_chain(
        ledger=provenance_ledger,
        attribution=AttributionAlignmentGate(),
        triangulation=TriangulationGate(),
    )
    verdict = chain.evaluate(claim_text, evidence_rows)
    if not verdict.ok:
        # provenance row already records the trip; refuse the claim.
        ...
"""
from __future__ import annotations

from .attribution import AttributionAlignmentGate, AttributionVerdict
from .composition import GateChainVerdict, gate_chain
from .triangulation import TriangulationGate, TriangulationVerdict

__all__ = [
    "AttributionAlignmentGate",
    "AttributionVerdict",
    "GateChainVerdict",
    "TriangulationGate",
    "TriangulationVerdict",
    "gate_chain",
]
