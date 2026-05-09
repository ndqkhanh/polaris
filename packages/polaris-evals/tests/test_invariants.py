"""Phase 1g: cross-model invariant check tests."""
from __future__ import annotations

from pathlib import Path

from polaris_core.memory import Evidence, ProvenanceLedger
from polaris_evals import check_cross_model_invariant


def test_no_audited_claims_passes(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    led.append(claim_id="c-1", text="t", emitted_by="x", evidence=[Evidence(kind="paper", locator="p:1")])
    report = check_cross_model_invariant(tmp_path, model_family_index={})
    assert report.audited_claims == 0
    assert report.passed is True


def test_cross_family_audited_claim_passes(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    led.append(
        claim_id="c-1",
        text="t",
        emitted_by="claude-3-5",
        evidence=[Evidence(kind="paper", locator="p:1")],
        verdict={"reviewer_model_id": "gpt-4o", "verdict": "supported"},
    )
    report = check_cross_model_invariant(
        tmp_path,
        model_family_index={"claude-3-5": "anthropic", "gpt-4o": "openai"},
    )
    assert report.audited_claims == 1
    assert report.passed is True
    assert report.violations == ()


def test_same_family_audited_claim_violates(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    led.append(
        claim_id="c-bad",
        text="t",
        emitted_by="claude-3-5",
        evidence=[Evidence(kind="paper", locator="p:1")],
        verdict={"reviewer_model_id": "claude-3-haiku", "verdict": "supported"},
    )
    report = check_cross_model_invariant(
        tmp_path,
        model_family_index={"claude-3-5": "anthropic", "claude-3-haiku": "anthropic"},
    )
    assert report.passed is False
    assert len(report.violations) == 1
    v = report.violations[0]
    assert v.claim_id == "c-bad"
    assert v.emitter_family == "anthropic"
    assert v.reviewer_family == "anthropic"


def test_unknown_model_family_is_treated_as_violation(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    led.append(
        claim_id="c-mystery",
        text="t",
        emitted_by="some-new-model",
        evidence=[Evidence(kind="paper", locator="p:1")],
        verdict={"reviewer_model_id": "another-new-model", "verdict": "supported"},
    )
    report = check_cross_model_invariant(tmp_path, model_family_index={})
    assert report.passed is False
    v = report.violations[0]
    assert v.emitter_family == "unknown"
    assert v.reviewer_family == "unknown"


def test_violation_to_dict_carries_diagnostic_payload(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    led.append(
        claim_id="c-bad",
        text="t",
        emitted_by="m1",
        evidence=[Evidence(kind="paper", locator="p:1")],
        verdict={"reviewer_model_id": "m2", "verdict": "supported"},
    )
    report = check_cross_model_invariant(
        tmp_path, model_family_index={"m1": "x", "m2": "x"}
    )
    payload = report.violations[0].to_dict()
    assert payload["claim_id"] == "c-bad"
    assert payload["emitter_family"] == "x"
    assert payload["reviewer_family"] == "x"
