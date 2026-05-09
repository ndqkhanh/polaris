"""P44 — MemoryToolset tests."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from polaris_core.memory import (
    Claim,
    Evidence,
    GateOutcome,
    MemoryToolset,
    NodeKind,
    PPRRetriever,
    ProgramGraph,
    ProvenanceLedger,
    three_gate_and,
)
from polaris_core.observability.hir import HIREmitter, HIREventKind


def _toolset(tmp_path: Path, **overrides) -> MemoryToolset:
    graph = ProgramGraph(tmp_path / "graph")
    graph.add_node("attention", NodeKind.IDEA, title="Attention mechanism")
    ledger = ProvenanceLedger(tmp_path / "prov")
    retriever = PPRRetriever(graph=graph)
    retriever.build_index([])
    emitter = HIREmitter(tmp_path / "events")
    return MemoryToolset(
        ledger=ledger, retriever=retriever, emitter=emitter, **overrides,
    )


def _read_events(emitter: HIREmitter) -> list[dict]:
    if not emitter.path.exists():
        return []
    return [json.loads(line) for line in emitter.path.read_text().splitlines() if line.strip()]


# --- claim_emit -----------------------------------------------------


def test_claim_emit_persists_and_emits_pair(tmp_path: Path) -> None:
    ts = _toolset(tmp_path)
    c = ts.claim_emit(
        claim_id="c1", text="attention works via softmax",
        emitted_by="test", program_node_id="attention",
    )
    assert c is not None
    assert ts.ledger.has("c1")
    events = _read_events(ts.emitter)
    kinds = [e["kind"] for e in events]
    assert HIREventKind.MEMORY_CLAIM_EMIT_START.value in kinds
    assert HIREventKind.MEMORY_CLAIM_EMIT_END.value in kinds
    end_evt = next(e for e in events if e["kind"] == HIREventKind.MEMORY_CLAIM_EMIT_END.value)
    assert end_evt["payload"]["ok"] is True


def test_claim_emit_gate_rejects_blocks_persist(tmp_path: Path) -> None:
    def gate(_claim: Claim) -> GateOutcome:
        return GateOutcome(allowed=False, reason="ClaimGate.unverifiable")
    ts = _toolset(tmp_path, gate=gate)
    out = ts.claim_emit(claim_id="c1", text="x", emitted_by="t")
    assert out is None
    assert not ts.ledger.has("c1")
    events = _read_events(ts.emitter)
    end_evt = next(e for e in events if e["kind"] == HIREventKind.MEMORY_CLAIM_EMIT_END.value)
    assert end_evt["payload"]["ok"] is False
    assert "ClaimGate.unverifiable" in end_evt["payload"]["reason"]


def test_claim_emit_gate_allowed(tmp_path: Path) -> None:
    def gate(_claim: Claim) -> GateOutcome:
        return GateOutcome(allowed=True)
    ts = _toolset(tmp_path, gate=gate)
    c = ts.claim_emit(claim_id="c1", text="x", emitted_by="t")
    assert c is not None and ts.ledger.has("c1")


# --- claim_search ---------------------------------------------------


def test_claim_search_returns_results_and_emits_pair(tmp_path: Path) -> None:
    ts = _toolset(tmp_path)
    ts.claim_emit(
        claim_id="c1", text="attention computes weighted sums",
        emitted_by="t", program_node_id="attention",
    )
    ts.improve()  # rebuild index over the new claim
    results = ts.claim_search("attention", top_k=3)
    assert len(results) >= 1
    assert results[0].claim.claim_id == "c1"
    events = _read_events(ts.emitter)
    kinds = [e["kind"] for e in events]
    assert HIREventKind.MEMORY_CLAIM_SEARCH_START.value in kinds
    assert HIREventKind.MEMORY_CLAIM_SEARCH_END.value in kinds


def test_claim_search_empty_index_returns_empty(tmp_path: Path) -> None:
    ts = _toolset(tmp_path)
    results = ts.claim_search("anything")
    assert results == ()


def test_claim_search_active_at_filter(tmp_path: Path) -> None:
    """active_at threads through the retriever to exclude pre-valid claims."""
    ts = _toolset(tmp_path)
    ts.ledger.append(
        claim_id="future", text="attention", emitted_by="t",
        valid_at=200.0,
    )
    ts.improve()
    results = ts.claim_search("attention", top_k=5, active_at=150.0)
    assert all(r.claim.claim_id != "future" for r in results)


# --- claim_retract --------------------------------------------------


def test_claim_retract_marks_invalid_at_and_emits_event(tmp_path: Path) -> None:
    ts = _toolset(tmp_path)
    ts.claim_emit(claim_id="c1", text="x", emitted_by="t")
    retracted = ts.claim_retract("c1", reason="superseded")
    assert retracted.is_retracted
    events = _read_events(ts.emitter)
    retract_evt = next(
        e for e in events if e["kind"] == HIREventKind.MEMORY_CLAIM_RETRACT.value
    )
    assert retract_evt["payload"]["claim_id"] == "c1"
    assert retract_evt["payload"]["reason"] == "superseded"


def test_claim_retract_propagates_audit_error(tmp_path: Path) -> None:
    """Empty reason → ledger raises BL-CLAIM-RETRACT-AUDIT; toolset propagates."""
    ts = _toolset(tmp_path)
    ts.claim_emit(claim_id="c1", text="x", emitted_by="t")
    with pytest.raises(ValueError, match="BL-CLAIM-RETRACT-AUDIT"):
        ts.claim_retract("c1", reason="")


# --- improve --------------------------------------------------------


def test_improve_rebuilds_index_and_returns_counts(tmp_path: Path) -> None:
    ts = _toolset(tmp_path)
    ts.claim_emit(claim_id="c1", text="attention", emitted_by="t",
                  program_node_id="attention")
    ts.claim_emit(claim_id="c2", text="softmax", emitted_by="t")
    ts.claim_retract("c1", reason="bad")
    result = ts.improve()
    assert result.rebuilt_index is True
    assert result.active_claims_indexed == 1
    assert result.retracted_claims_skipped == 1


def test_improve_emits_start_end_events(tmp_path: Path) -> None:
    ts = _toolset(tmp_path)
    ts.improve()
    events = _read_events(ts.emitter)
    kinds = [e["kind"] for e in events]
    assert HIREventKind.MEMORY_IMPROVE_START.value in kinds
    assert HIREventKind.MEMORY_IMPROVE_END.value in kinds


def test_improve_after_retract_excludes_from_search(tmp_path: Path) -> None:
    """End-to-end: retract + improve → search no longer returns the claim."""
    ts = _toolset(tmp_path)
    ts.claim_emit(claim_id="c1", text="attention",
                  emitted_by="t", program_node_id="attention")
    ts.improve()
    assert any(r.claim.claim_id == "c1" for r in ts.claim_search("attention"))
    ts.claim_retract("c1", reason="bad")
    ts.improve()
    assert not any(r.claim.claim_id == "c1" for r in ts.claim_search("attention"))


# --- cost envelope (BL-MEMORY-TOOL-COST) ---------------------------


def test_cost_tracking_increments_per_op(tmp_path: Path) -> None:
    ts = _toolset(tmp_path, cost_per_op_usd=0.01)
    initial = ts.cost_used_usd
    ts.claim_emit(claim_id="c1", text="x", emitted_by="t")
    after_emit = ts.cost_used_usd
    ts.claim_search("x")
    after_search = ts.cost_used_usd
    assert after_emit > initial
    assert after_search > after_emit


def test_cost_overcap_emits_budget_event_but_does_not_skip(tmp_path: Path) -> None:
    """BL-MEMORY-TOOL-COST: over-cap calls emit BUDGET_CAP_HIT but still run."""
    ts = _toolset(tmp_path, cost_per_op_usd=1.0, cost_envelope_usd=0.5)
    c = ts.claim_emit(claim_id="c1", text="x", emitted_by="t")
    # Op still executed.
    assert c is not None
    events = _read_events(ts.emitter)
    cap_hits = [e for e in events if e["kind"] == HIREventKind.BUDGET_CAP_HIT.value]
    assert cap_hits, "expected at least one BUDGET_CAP_HIT after exceeding envelope"
    assert cap_hits[0]["payload"]["subsystem"] == "MemoryToolset"


# --- payload preview (text/query truncation) -----------------------


def test_emit_payload_preview_truncates_long_text(tmp_path: Path) -> None:
    ts = _toolset(tmp_path)
    long_text = "a" * 1000
    ts.claim_emit(claim_id="c1", text=long_text, emitted_by="t")
    events = _read_events(ts.emitter)
    start_evt = next(e for e in events if e["kind"] == HIREventKind.MEMORY_CLAIM_EMIT_START.value)
    assert len(start_evt["payload"]["text_preview"]) == 200


# --- three_gate_and wiring (v2.2 P29 composed into MemoryToolset) ----


def test_three_gate_and_rejects_no_evidence(tmp_path: Path) -> None:
    """ClaimGate precondition: no evidence rows → reject."""
    ts = _toolset(tmp_path, gate=three_gate_and())
    out = ts.claim_emit(claim_id="c1", text="something", emitted_by="t")
    assert out is None
    assert not ts.ledger.has("c1")
    events = _read_events(ts.emitter)
    end_evt = next(e for e in events if e["kind"] == HIREventKind.MEMORY_CLAIM_EMIT_END.value)
    assert end_evt["payload"]["ok"] is False
    assert "ClaimGate" in end_evt["payload"]["reason"]


def test_three_gate_and_passes_aligned_claim(tmp_path: Path) -> None:
    """Well-attributed claim with concordant evidence passes the chain."""
    # Build evidence whose `note` strongly aligns with the claim text;
    # the AttributionAlignmentGate uses Evidence.note as the passage by
    # default. Two non-conflicting evidence rows trigger triangulation OK.
    ev_text = "transformers use multi-head self-attention with softmax."
    ev1 = Evidence(kind="paper", locator="paper-1", hash="h1", note=ev_text,
                   source_kind="arxiv", source_id="1706.03762", trust_tier="T1")
    ev2 = Evidence(kind="paper", locator="paper-2", hash="h2", note=ev_text,
                   source_kind="arxiv", source_id="2103.05247", trust_tier="T1")
    ts = _toolset(tmp_path, gate=three_gate_and())
    out = ts.claim_emit(
        claim_id="c1",
        text="transformers use multi-head self-attention with softmax",
        emitted_by="t",
        evidence=[ev1, ev2],
    )
    assert out is not None
    assert ts.ledger.has("c1")


def test_three_gate_and_rejects_misattributed(tmp_path: Path) -> None:
    """When alternatives align better than cited, AttributionGate trips."""
    cited = Evidence(kind="paper", locator="paper-1", hash="h1",
                     note="completely orthogonal text about plants",
                     source_kind="arxiv", source_id="x", trust_tier="T1")
    def alts(_claim: Claim) -> tuple[str, ...]:
        return ("transformers use multi-head self-attention with softmax",)
    ts = _toolset(
        tmp_path,
        gate=three_gate_and(alternative_resolver=alts),
    )
    out = ts.claim_emit(
        claim_id="c1",
        text="transformers use multi-head self-attention with softmax",
        emitted_by="t",
        evidence=[cited],
    )
    assert out is None
    events = _read_events(ts.emitter)
    end_evt = next(e for e in events if e["kind"] == HIREventKind.MEMORY_CLAIM_EMIT_END.value)
    assert end_evt["payload"]["ok"] is False
    # Either AttributionAlignmentGate (alt > cited) or the alignment threshold
    # trip — both are valid rejections that surface in the reason.
    assert "AttributionAlignmentGate" in end_evt["payload"]["reason"]


def test_three_gate_and_uses_passage_resolver(tmp_path: Path) -> None:
    """Passage resolver replaces Evidence.note as the source text."""
    # Evidence.note is empty; without a resolver attribution would fail.
    ev = Evidence(kind="paper", locator="paper-1", hash="h1", note="",
                  source_kind="arxiv", source_id="x", trust_tier="T1")
    ev2 = Evidence(kind="paper", locator="paper-2", hash="h2", note="",
                   source_kind="arxiv", source_id="y", trust_tier="T1")

    def passages(claim: Claim) -> dict[str, str]:
        # Same exact text as claim → max alignment.
        return {e.locator: claim.text for e in claim.evidence}

    ts = _toolset(tmp_path, gate=three_gate_and(passage_resolver=passages))
    out = ts.claim_emit(
        claim_id="c1",
        text="transformers use multi-head self-attention with softmax",
        emitted_by="t",
        evidence=[ev, ev2],
    )
    assert out is not None
