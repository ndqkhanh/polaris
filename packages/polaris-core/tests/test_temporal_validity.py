"""P43 — Temporal validity tests for ProvenanceLedger + Claim."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from polaris_core.memory import Claim, Evidence, ProvenanceLedger


def _ledger(tmp_path: Path) -> ProvenanceLedger:
    return ProvenanceLedger(tmp_path)


# --- Claim.is_active_at semantics ----------------------------------------


def test_is_active_at_legacy_claim_no_valid_at() -> None:
    """Legacy claim with no valid_at: emitted_ts is the default valid_at."""
    c = Claim(
        claim_id="c1", text="x", emitted_by="t", emitted_ts=100.0,
        valid_at=None, invalid_at=None,
    )
    assert c.is_active_at(50.0) is False     # before emission
    assert c.is_active_at(100.0) is True
    assert c.is_active_at(500.0) is True


def test_is_active_at_explicit_valid_at_window() -> None:
    c = Claim(
        claim_id="c1", text="x", emitted_by="t", emitted_ts=100.0,
        valid_at=100.0, invalid_at=200.0,
    )
    assert c.is_active_at(99.0) is False
    assert c.is_active_at(150.0) is True
    assert c.is_active_at(199.99) is True
    assert c.is_active_at(200.0) is False    # invalid_at is exclusive
    assert c.is_active_at(300.0) is False


def test_is_retracted_property() -> None:
    live = Claim(
        claim_id="a", text="x", emitted_by="t", emitted_ts=1.0,
    )
    retracted = Claim(
        claim_id="b", text="x", emitted_by="t", emitted_ts=1.0,
        invalid_at=2.0, retraction_reason="superseded",
    )
    assert live.is_retracted is False
    assert retracted.is_retracted is True


# --- ProvenanceLedger.append populates valid_at -------------------------


def test_append_defaults_valid_at_to_emitted_ts(tmp_path: Path) -> None:
    led = _ledger(tmp_path)
    c = led.append(claim_id="c1", text="hello", emitted_by="test")
    assert c.valid_at == c.emitted_ts
    assert c.invalid_at is None
    assert c.retraction_reason == ""


def test_append_explicit_valid_at(tmp_path: Path) -> None:
    led = _ledger(tmp_path)
    c = led.append(claim_id="c1", text="hello", emitted_by="test", valid_at=500.0)
    assert c.valid_at == 500.0


# --- retract() ----------------------------------------------------------


def test_retract_marks_invalid_at_and_reason(tmp_path: Path) -> None:
    led = _ledger(tmp_path)
    led.append(claim_id="c1", text="old fact", emitted_by="t")
    r = led.retract("c1", reason="superseded by c2")
    assert r.invalid_at is not None
    assert r.retraction_reason == "superseded by c2"
    assert led.get("c1").is_retracted


def test_retract_requires_reason(tmp_path: Path) -> None:
    """BL-CLAIM-RETRACT-AUDIT: empty reason rejected."""
    led = _ledger(tmp_path)
    led.append(claim_id="c1", text="x", emitted_by="t")
    with pytest.raises(ValueError, match="BL-CLAIM-RETRACT-AUDIT"):
        led.retract("c1", reason="")
    with pytest.raises(ValueError, match="BL-CLAIM-RETRACT-AUDIT"):
        led.retract("c1", reason="   ")


def test_retract_unknown_claim_raises(tmp_path: Path) -> None:
    led = _ledger(tmp_path)
    with pytest.raises(KeyError):
        led.retract("ghost", reason="testing")


def test_retract_appends_audit_row(tmp_path: Path) -> None:
    """Both the original and the retraction row should appear in the JSONL file."""
    led = _ledger(tmp_path)
    led.append(claim_id="c1", text="x", emitted_by="t")
    led.retract("c1", reason="bad evidence")
    rows = led.path.read_text(encoding="utf-8").strip().splitlines()
    assert len(rows) == 2  # original + retraction


def test_retract_preserves_evidence_and_program_node(tmp_path: Path) -> None:
    led = _ledger(tmp_path)
    ev = Evidence(kind="url", locator="https://x", hash="abc")
    led.append(
        claim_id="c1", text="x", emitted_by="t",
        evidence=[ev], program_node_id="paper-1",
    )
    r = led.retract("c1", reason="r")
    assert r.evidence == (ev,)
    assert r.program_node_id == "paper-1"


# --- un_retract() -------------------------------------------------------


def test_un_retract_clears_invalid_at(tmp_path: Path) -> None:
    led = _ledger(tmp_path)
    led.append(claim_id="c1", text="x", emitted_by="t")
    led.retract("c1", reason="false alarm")
    rev = led.un_retract("c1", reason="evidence reconfirmed")
    assert rev.invalid_at is None
    assert rev.retraction_reason.startswith("un-retracted:")


def test_un_retract_noop_on_live_claim(tmp_path: Path) -> None:
    led = _ledger(tmp_path)
    c = led.append(claim_id="c1", text="x", emitted_by="t")
    rev = led.un_retract("c1", reason="harmless")
    assert rev == c


def test_un_retract_requires_reason(tmp_path: Path) -> None:
    led = _ledger(tmp_path)
    led.append(claim_id="c1", text="x", emitted_by="t")
    with pytest.raises(ValueError, match="BL-CLAIM-RETRACT-AUDIT"):
        led.un_retract("c1", reason="")


# --- active_at / active_now -------------------------------------------


def test_active_at_filters_retracted(tmp_path: Path) -> None:
    led = _ledger(tmp_path)
    led.append(claim_id="c1", text="x", emitted_by="t")
    led.append(claim_id="c2", text="y", emitted_by="t")
    led.retract("c1", reason="bad")
    active = {c.claim_id for c in led.active_now()}
    assert "c2" in active
    assert "c1" not in active


def test_active_at_respects_query_ts(tmp_path: Path) -> None:
    led = _ledger(tmp_path)
    led.append(claim_id="c1", text="x", emitted_by="t", valid_at=100.0)
    led.append(claim_id="c2", text="y", emitted_by="t", valid_at=200.0)
    at_150 = {c.claim_id for c in led.active_at(150.0)}
    assert at_150 == {"c1"}
    at_250 = {c.claim_id for c in led.active_at(250.0)}
    assert at_250 == {"c1", "c2"}


def test_active_at_excludes_retraction_at_query_ts(tmp_path: Path) -> None:
    """Retracted claim is excluded once query_ts >= invalid_at."""
    led = _ledger(tmp_path)
    led.append(claim_id="c1", text="x", emitted_by="t", valid_at=100.0)
    led.retract("c1", reason="bad", retraction_ts=500.0)
    # Before retraction: still active.
    assert "c1" in {c.claim_id for c in led.active_at(300.0)}
    # After retraction: gone.
    assert "c1" not in {c.claim_id for c in led.active_at(600.0)}


# --- Ledger persistence + reload --------------------------------------


def test_reload_replays_retraction_state(tmp_path: Path) -> None:
    led1 = _ledger(tmp_path)
    led1.append(claim_id="c1", text="x", emitted_by="t")
    led1.retract("c1", reason="bad")

    # Re-instantiate (simulates restart).
    led2 = ProvenanceLedger(tmp_path)
    c = led2.get("c1")
    assert c.is_retracted
    assert c.retraction_reason == "bad"


def test_reload_legacy_rows_default_valid_at(tmp_path: Path) -> None:
    """A pre-v2.5 row written without valid_at must read back cleanly."""
    led = _ledger(tmp_path)
    legacy_path = led.path
    # Hand-write a legacy-shaped row (no valid_at / invalid_at / retraction_reason).
    import json
    legacy_path.parent.mkdir(parents=True, exist_ok=True)
    with legacy_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps({
            "claim_id": "legacy", "text": "x", "emitted_by": "t",
            "emitted_ts": 100.0, "evidence": [], "verdict": None,
            "program_node_id": None,
        }))
        f.write("\n")
    reloaded = ProvenanceLedger(tmp_path)
    c = reloaded.get("legacy")
    assert c.valid_at is None  # field absent in raw row
    # is_active_at should still work via emitted_ts fallback.
    assert c.is_active_at(150.0) is True
    assert c.is_active_at(50.0) is False
