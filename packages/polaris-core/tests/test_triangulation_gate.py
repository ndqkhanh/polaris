"""TriangulationGate tests (v2.2 P29 / Contradiction-to-Consensus)."""
from __future__ import annotations

from polaris_core.memory.provenance import Evidence
from polaris_core.permissions.gates import TriangulationGate


def _ev(source_kind: str, *, note: str = "", trust_tier: str = "T1-PEER-REVIEWED",
        kind: str = "snippet") -> Evidence:
    return Evidence(
        kind=kind,
        locator=f"{source_kind}-row",
        note=note,
        source_kind=source_kind,
        trust_tier=trust_tier,
    )


def test_triangulation_speculative_when_only_one_source_kind() -> None:
    gate = TriangulationGate()
    out = gate.evaluate("a claim", [_ev("arxiv"), _ev("arxiv")])
    assert out.ok
    assert out.speculative
    assert out.bright_line == "BL-CITE-TRIANGULATION"


def test_triangulation_passes_with_two_agreeing_kinds() -> None:
    gate = TriangulationGate()
    out = gate.evaluate("a claim", [_ev("arxiv"), _ev("openalex"), _ev("crossref")])
    assert out.ok
    assert not out.speculative
    assert out.agreement_ratio == 1.0


def test_triangulation_trips_when_disagreement_present() -> None:
    gate = TriangulationGate(min_agreement_ratio=0.5)
    out = gate.evaluate("a claim", [
        _ev("arxiv", trust_tier="T1-PEER-REVIEWED"),
        _ev("openalex", note="DISAGREE: this finding does not replicate", trust_tier="T1-PEER-REVIEWED"),
    ])
    assert not out.ok
    assert out.bright_line == "BL-CITE-TRIANGULATION"


def test_triangulation_counter_evidence_kind_signals_disagreement() -> None:
    gate = TriangulationGate(min_agreement_ratio=0.5)
    out = gate.evaluate("a claim", [
        _ev("arxiv", trust_tier="T1-PEER-REVIEWED"),
        _ev("openalex", trust_tier="T1-PEER-REVIEWED", kind="counter-evidence"),
    ])
    assert not out.ok


def test_triangulation_tier_weighted_vote_red_does_not_count() -> None:
    """RED-tier evidence weight is zero — does not count toward agreement."""
    gate = TriangulationGate()
    out = gate.evaluate("a claim", [
        _ev("arxiv", trust_tier="T1-PEER-REVIEWED"),
        _ev("openalex", trust_tier="T1-PEER-REVIEWED"),
        _ev("blog", trust_tier="RED-PREDATORY"),
    ])
    # 2 agreeing kinds at full weight; 1 RED at weight 0 → still passes.
    assert out.ok


def test_triangulation_no_evidence_is_failure() -> None:
    gate = TriangulationGate()
    out = gate.evaluate("a claim", [])
    assert not out.ok
    assert out.bright_line == "BL-CITE-TRIANGULATION"
