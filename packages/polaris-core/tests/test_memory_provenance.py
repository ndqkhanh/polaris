"""Phase 1b: Provenance Ledger tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_core.memory import Evidence, ProvenanceLedger


def test_append_basic_claim(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    c = led.append(
        claim_id="c-1",
        text="Method X improves accuracy by 3.4%.",
        emitted_by="claude-3-5",
        evidence=[
            Evidence(
                kind="paper",
                locator="program_graph:paper-arxiv-1234.5678",
                hash="sha256:abc",
                captured_ts=1.0,
            ),
        ],
    )
    assert c.claim_id == "c-1"
    assert led.has("c-1")
    assert led.get("c-1").text.startswith("Method X")
    assert led.get("c-1").evidence[0].kind == "paper"


def test_append_empty_text_raises(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    with pytest.raises(ValueError):
        led.append(claim_id="c-1", text="   ", emitted_by="m")


def test_append_persists_to_disk(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    led.append(claim_id="c-1", text="t", emitted_by="m")
    rows = led.path.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 1


def test_ledger_replays_from_disk(tmp_path: Path) -> None:
    l1 = ProvenanceLedger(tmp_path)
    l1.append(
        claim_id="c-1",
        text="Method X works.",
        emitted_by="m",
        evidence=[Evidence(kind="url", locator="https://example.com/x")],
        verdict={"reviewer_model_id": "gpt-4o", "verdict": "supported"},
        program_node_id="claim-1",
    )
    l2 = ProvenanceLedger(tmp_path)
    assert len(l2) == 1
    c = l2.get("c-1")
    assert c.evidence[0].locator == "https://example.com/x"
    assert c.verdict is not None
    assert c.verdict["verdict"] == "supported"
    assert c.program_node_id == "claim-1"


def test_claims_for_node_filter(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    led.append(claim_id="c-1", text="t", emitted_by="m", program_node_id="n-1")
    led.append(claim_id="c-2", text="t", emitted_by="m", program_node_id="n-2")
    led.append(claim_id="c-3", text="t", emitted_by="m", program_node_id="n-1")
    out = led.claims_for_node("n-1")
    assert {c.claim_id for c in out} == {"c-1", "c-3"}
