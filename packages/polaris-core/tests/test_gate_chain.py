"""Gate-chain composition tests (v2.2 P29 — three-gate AND)."""
from __future__ import annotations

from polaris_core.memory.provenance import Evidence
from polaris_core.permissions.gates import (
    AttributionAlignmentGate,
    TriangulationGate,
    gate_chain,
)


def _ev(source_kind: str, note: str, *, trust_tier: str = "T1-PEER-REVIEWED",
        kind: str = "snippet") -> Evidence:
    return Evidence(
        kind=kind,
        locator=f"{source_kind}/abc",
        note=note,
        source_kind=source_kind,
        trust_tier=trust_tier,
    )


def test_chain_short_circuits_on_no_evidence() -> None:
    chain = gate_chain()
    out = chain.evaluate("a claim", [])
    assert not out.ok
    assert out.failing_gate == "ClaimGate"
    assert out.bright_line == "BL-CLAIM-NO-EVIDENCE"
    assert out.attribution is None
    assert out.triangulation is None


def test_chain_short_circuits_on_attribution_failure() -> None:
    chain = gate_chain()
    out = chain.evaluate(
        "Transformers compute attention via dot-product softmax",
        [_ev("arxiv", "cyclic voltammetry on lithium electrodes")],
    )
    assert not out.ok
    assert out.failing_gate == "AttributionAlignmentGate"
    assert out.bright_line == "BL-CITE-ATTRIBUTION"
    # Triangulation is not consulted on attribution failure (short-circuit).
    assert out.triangulation is None


def test_chain_passes_when_all_three_gates_pass() -> None:
    chain = gate_chain()
    note = "Polaris uses cross-family adversarial review for every emitted claim"
    out = chain.evaluate(
        "polaris uses cross-family adversarial review",
        [_ev("arxiv", note), _ev("openalex", note)],
    )
    assert out.ok
    assert out.failing_gate is None
    assert out.attribution is not None and out.attribution.ok
    assert out.triangulation is not None and out.triangulation.ok


def test_chain_trips_on_triangulation_disagreement() -> None:
    note = "Polaris uses cross-family adversarial review"
    chain = gate_chain()
    out = chain.evaluate(
        "polaris uses cross-family adversarial review",
        [
            _ev("arxiv", note),
            _ev("openalex", "DISAGREE: " + note),
        ],
    )
    assert not out.ok
    assert out.failing_gate == "TriangulationGate"
    assert out.bright_line == "BL-CITE-TRIANGULATION"
    # Attribution passed before triangulation tripped.
    assert out.attribution is not None and out.attribution.ok


def test_chain_speculative_when_only_one_source_kind() -> None:
    note = "Polaris uses cross-family adversarial review"
    chain = gate_chain()
    out = chain.evaluate(
        "polaris uses cross-family adversarial review",
        [_ev("arxiv", note), _ev("arxiv", note)],
    )
    assert out.ok
    assert out.speculative
