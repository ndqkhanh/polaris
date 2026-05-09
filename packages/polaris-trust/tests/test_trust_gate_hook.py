"""TrustGateHook (ClaimGate composition) tests."""
from __future__ import annotations

from polaris_core.hooks import HookContext, HookKind
from polaris_core.hooks.claim_gate import EmittedClaim
from polaris_core.memory import Evidence, ProvenanceLedger
from polaris_trust import TrustGateHook, TrustTier


def _ledger(tmp_path) -> ProvenanceLedger:
    return ProvenanceLedger(tmp_path)


def _ctx(claim_id: str, text: str = "x") -> HookContext:
    return HookContext(
        kind=HookKind.BEFORE_CLAIM,
        payload=EmittedClaim(claim_id=claim_id, text=text, emitted_by="exec/test"),
    )


def test_pass_through_without_provenance(tmp_path) -> None:
    led = _ledger(tmp_path)
    hook = TrustGateHook(led)
    res = hook.run(_ctx("c-1"))
    assert res.ok   # ClaimGate proper handles the missing-provenance veto


def test_red_only_evidence_blocks(tmp_path) -> None:
    led = _ledger(tmp_path)
    led.append(
        claim_id="c-1",
        text="claim",
        emitted_by="exec/test",
        evidence=[
            Evidence(kind="paper", locator="doi:10.1/bad", trust_tier=TrustTier.RED_RETRACTED.value),
        ],
    )
    hook = TrustGateHook(led)
    res = hook.run(_ctx("c-1"))
    assert not res.ok
    assert "BL-EVIDENCE-RETRACTED" in res.message


def test_t3_only_passes_with_speculative_marker(tmp_path) -> None:
    led = _ledger(tmp_path)
    led.append(
        claim_id="c-2",
        text="claim",
        emitted_by="exec/test",
        evidence=[
            Evidence(kind="url", locator="https://blog/x", trust_tier=TrustTier.T3_DISCUSSION.value),
        ],
    )
    hook = TrustGateHook(led)
    res = hook.run(_ctx("c-2"))
    assert res.ok
    assert "BL-EVIDENCE-T3-ONLY" in res.message


def test_mixed_evidence_passes(tmp_path) -> None:
    led = _ledger(tmp_path)
    led.append(
        claim_id="c-3",
        text="claim",
        emitted_by="exec/test",
        evidence=[
            Evidence(kind="paper", locator="doi:10.1/g", trust_tier=TrustTier.T1_PEER_REVIEWED.value),
            Evidence(kind="url", locator="https://blog/x", trust_tier=TrustTier.T3_DISCUSSION.value),
        ],
    )
    hook = TrustGateHook(led)
    res = hook.run(_ctx("c-3"))
    assert res.ok
    assert "ok" in res.message
