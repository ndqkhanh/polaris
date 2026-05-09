"""Memory tool-call surface (v2.5 P44).

Letta argues that *memory ops should be tool calls in the agent's
reasoning trace, not out-of-band runtime infrastructure*. This module
exposes a single ``MemoryToolset`` with four ops — ``claim_emit``,
``claim_search``, ``claim_retract``, ``improve`` — each of which:

1. Emits a typed HIR start event with the input payload.
2. Calls the underlying primitive
   (:class:`~polaris_core.memory.provenance.ProvenanceLedger` or
   :class:`~polaris_core.memory.ppr_fusion.PPRRetriever`).
3. Emits a typed HIR end event with the result + ``ok=True/False``.

The toolset composes with — but does not replace — the existing
auto_creator + research-lit emit path. Agents that want explicit
memory ops in their reasoning trace use this surface; legacy callers
keep working unchanged.

See [POLARIS_V2_5_MEMORY_PLAN.md §2 P44](../../../../POLARIS_V2_5_MEMORY_PLAN.md).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional, Sequence

from ..observability.hir import HIREmitter, HIREventKind
from ..permissions.gates import (
    AttributionAlignmentGate,
    GateChainVerdict,
    TriangulationGate,
    gate_chain,
)
from .ppr_fusion import PPRRetriever, RetrievalResult
from .provenance import Claim, Evidence, ProvenanceLedger


# A bright-line gate function: receives a draft Claim, returns
# (allowed, reason). If allowed=False, claim_emit aborts and emits
# ok=False with `reason` in the payload.
GateFn = Callable[[Claim], "GateOutcome"]


@dataclass(frozen=True)
class GateOutcome:
    """Result of a bright-line gate check."""

    allowed: bool
    reason: str = ""


@dataclass(frozen=True)
class ImproveResult:
    """Outcome of a ``MemoryToolset.improve()`` call."""

    rebuilt_index: bool
    active_claims_indexed: int
    retracted_claims_skipped: int
    duration_s: float


@dataclass
class MemoryToolset:
    """Letta-style memory tool surface for Polaris.

    The toolset is *opt-in*: existing claim emit paths still work
    directly through :class:`ProvenanceLedger`. Agents that want
    explicit memory ops in their reasoning trace inject this surface.
    """

    ledger: ProvenanceLedger
    retriever: PPRRetriever
    emitter: HIREmitter

    gate: Optional[GateFn] = None
    cost_envelope_usd: float = float("inf")
    cost_per_op_usd: float = 0.0001     # nominal — replaced by callers wiring real cost

    # Mutable runtime state.
    _cost_used_usd: float = field(default=0.0, init=False)

    # --- public API ------------------------------------------------------

    def claim_emit(
        self,
        *,
        claim_id: str,
        text: str,
        emitted_by: str,
        evidence: Iterable[Evidence] = (),
        verdict: dict | None = None,
        program_node_id: str | None = None,
        valid_at: float | None = None,
    ) -> Claim | None:
        """Emit a claim through the gate stack and persist.

        Returns the persisted ``Claim`` on success, ``None`` if the gate
        rejected the emit. Both outcomes emit a ``MEMORY_CLAIM_EMIT_END``
        HIR event with ``ok=`` set accordingly.
        """
        self._charge_op("claim_emit")
        self.emitter.emit(
            HIREventKind.MEMORY_CLAIM_EMIT_START,
            {
                "claim_id": claim_id,
                "emitted_by": emitted_by,
                "program_node_id": program_node_id,
                "text_preview": text[:200],
            },
        )
        # Build a draft to feed the gate before persisting.
        evidence_tuple = tuple(evidence)
        draft = Claim(
            claim_id=claim_id,
            text=text,
            emitted_by=emitted_by,
            emitted_ts=time.time(),
            evidence=evidence_tuple,
            verdict=dict(verdict) if verdict else None,
            program_node_id=program_node_id,
            valid_at=valid_at,
        )
        if self.gate is not None:
            outcome = self.gate(draft)
            if not outcome.allowed:
                self.emitter.emit(
                    HIREventKind.MEMORY_CLAIM_EMIT_END,
                    {"claim_id": claim_id, "ok": False, "reason": outcome.reason},
                )
                return None

        persisted = self.ledger.append(
            claim_id=claim_id,
            text=text,
            emitted_by=emitted_by,
            evidence=evidence_tuple,
            verdict=verdict,
            program_node_id=program_node_id,
            valid_at=valid_at,
        )
        self.emitter.emit(
            HIREventKind.MEMORY_CLAIM_EMIT_END,
            {"claim_id": claim_id, "ok": True, "valid_at": persisted.valid_at},
        )
        return persisted

    def claim_search(
        self,
        query: str,
        *,
        top_k: int = 5,
        active_at: Optional[float] = None,
        min_score: float = 0.0,
    ) -> tuple[RetrievalResult, ...]:
        """Run PPR-fusion retrieval; return ranked results."""
        self._charge_op("claim_search")
        self.emitter.emit(
            HIREventKind.MEMORY_CLAIM_SEARCH_START,
            {
                "query_preview": query[:200],
                "top_k": top_k,
                "active_at": active_at,
            },
        )
        results = tuple(
            self.retriever.retrieve(
                query, top_k=top_k, active_at=active_at, min_score=min_score
            )
        )
        self.emitter.emit(
            HIREventKind.MEMORY_CLAIM_SEARCH_END,
            {
                "query_preview": query[:200],
                "result_count": len(results),
                "top_claim_id": results[0].claim.claim_id if results else None,
                "ok": True,
            },
        )
        return results

    def claim_retract(self, claim_id: str, *, reason: str) -> Claim:
        """Retract a claim; emits a single MEMORY_CLAIM_RETRACT event."""
        self._charge_op("claim_retract")
        retracted = self.ledger.retract(claim_id, reason=reason)
        self.emitter.emit(
            HIREventKind.MEMORY_CLAIM_RETRACT,
            {
                "claim_id": claim_id,
                "reason": reason,
                "invalid_at": retracted.invalid_at,
            },
        )
        return retracted

    def improve(self, *, half_life_days: int = 30) -> ImproveResult:
        """Re-index the retriever over currently-active claims.

        Heartbeat hook: P28's Consolidation cycle calls ``improve()`` to
        rebuild the index after retractions / new emissions. ``half_life_days``
        is reserved for future decay-weighted ranking; current MVP
        re-builds the index unconditionally.
        """
        self._charge_op("improve")
        self.emitter.emit(
            HIREventKind.MEMORY_IMPROVE_START,
            {"half_life_days": half_life_days},
        )
        start = time.time()
        active = self.ledger.active_now()
        all_claims = self.ledger.all()
        retracted = sum(1 for c in all_claims if c.is_retracted)
        self.retriever.build_index(active)
        duration = time.time() - start
        result = ImproveResult(
            rebuilt_index=True,
            active_claims_indexed=len(active),
            retracted_claims_skipped=retracted,
            duration_s=duration,
        )
        self.emitter.emit(
            HIREventKind.MEMORY_IMPROVE_END,
            {
                "ok": True,
                "rebuilt_index": True,
                "active_claims_indexed": result.active_claims_indexed,
                "retracted_claims_skipped": result.retracted_claims_skipped,
                "duration_s": result.duration_s,
            },
        )
        return result

    # --- internals -------------------------------------------------------

    def _charge_op(self, op: str) -> None:
        """Track per-op cost. Over-cap calls do NOT skip — they emit a
        BUDGET_CAP_HIT event so the runtime can choose to queue them.
        BL-MEMORY-TOOL-COST.
        """
        self._cost_used_usd += self.cost_per_op_usd
        if self._cost_used_usd > self.cost_envelope_usd:
            self.emitter.emit(
                HIREventKind.BUDGET_CAP_HIT,
                {
                    "subsystem": "MemoryToolset",
                    "op": op,
                    "cost_used_usd": self._cost_used_usd,
                    "cost_envelope_usd": self.cost_envelope_usd,
                },
            )

    @property
    def cost_used_usd(self) -> float:
        return self._cost_used_usd


# --- Convenience: wire the v2.2 three-gate AND into a GateFn ----------


PassageResolver = Callable[[Claim], dict[str, str]]
AlternativeResolver = Callable[[Claim], Sequence[str]]


def three_gate_and(
    *,
    attribution: AttributionAlignmentGate | None = None,
    triangulation: TriangulationGate | None = None,
    passage_resolver: Optional[PassageResolver] = None,
    alternative_resolver: Optional[AlternativeResolver] = None,
) -> GateFn:
    """Build a ``GateFn`` that runs the v2.2 three-gate AND.

    ClaimGate × AttributionAlignmentGate × TriangulationGate, short-circuiting
    on first failure. The returned function adapts the structured
    :class:`GateChainVerdict` to :class:`GateOutcome` so MemoryToolset
    can use it directly via ``gate=three_gate_and(...)``.

    ``passage_resolver`` and ``alternative_resolver`` are optional
    callbacks that supply per-claim text inputs to the attribution
    gate (the runtime decides where source snippets and alternatives
    come from — the toolset does not assume a substrate).
    """
    chain = gate_chain(attribution=attribution, triangulation=triangulation)

    def _gate(claim: Claim) -> GateOutcome:
        passages = passage_resolver(claim) if passage_resolver else None
        alternatives = alternative_resolver(claim) if alternative_resolver else None
        verdict: GateChainVerdict = chain.evaluate(
            claim.text,
            claim.evidence,
            passage_texts=passages,
            alternatives=alternatives,
        )
        if verdict.ok:
            return GateOutcome(allowed=True, reason=verdict.reason)
        return GateOutcome(
            allowed=False,
            reason=f"{verdict.failing_gate}: {verdict.reason}",
        )

    return _gate


__all__ = [
    "AlternativeResolver",
    "GateFn",
    "GateOutcome",
    "ImproveResult",
    "MemoryToolset",
    "PassageResolver",
    "three_gate_and",
]
