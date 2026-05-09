"""AttributionAlignmentGate tests (v2.2 P29 / CiteGuard)."""
from __future__ import annotations

from polaris_core.memory.provenance import Evidence
from polaris_core.permissions.gates import AttributionAlignmentGate


def _ev(locator: str, *, note: str = "", source_kind: str = "arxiv",
        trust_tier: str = "T2-PREPRINT") -> Evidence:
    return Evidence(
        kind="snippet",
        locator=locator,
        note=note,
        source_kind=source_kind,
        trust_tier=trust_tier,
    )


def test_attribution_passes_when_evidence_overlaps_claim() -> None:
    gate = AttributionAlignmentGate()
    claim = "Transformers compute attention via dot-product softmax"
    evidence = [_ev("e1", note="The transformer attention computes dot-product softmax over keys and queries")]
    out = gate.evaluate(claim, evidence)
    assert out.ok
    assert out.best_score >= 0.3


def test_attribution_trips_when_no_overlap() -> None:
    gate = AttributionAlignmentGate(min_alignment=0.3)
    claim = "Transformers compute attention via dot-product softmax"
    evidence = [_ev("e1", note="Methodology: we ran cyclic voltammetry on lithium electrodes")]
    out = gate.evaluate(claim, evidence)
    assert not out.ok
    assert out.bright_line == "BL-CITE-ATTRIBUTION"


def test_attribution_trips_when_alternative_is_stronger() -> None:
    gate = AttributionAlignmentGate(min_alignment=0.0)
    claim = "Transformers compute attention via dot-product softmax"
    evidence = [_ev("e1", note="transformers are neural networks")]
    alternatives = [
        "The transformer attention computes dot-product softmax over queries and keys",
    ]
    out = gate.evaluate(claim, evidence, alternatives=alternatives)
    assert not out.ok
    assert "misattributed" in out.reason
    assert out.bright_line == "BL-CITE-ATTRIBUTION"


def test_attribution_uses_supplied_passage_texts() -> None:
    gate = AttributionAlignmentGate()
    claim = "polaris uses cross-family adversarial review"
    evidence = [_ev("doi:10.x/abc", note="")]   # note empty
    passages = {"doi:10.x/abc": "Polaris adopts cross-family adversarial review for every emitted claim"}
    out = gate.evaluate(claim, evidence, passage_texts=passages)
    assert out.ok


def test_attribution_no_evidence_is_failure() -> None:
    gate = AttributionAlignmentGate()
    out = gate.evaluate("a claim", [])
    assert not out.ok
    assert out.bright_line == "BL-CITE-ATTRIBUTION"
