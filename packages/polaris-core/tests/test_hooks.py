"""Phase 1c: Hook bus + ClaimGate tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_core.hooks import (
    ClaimGate,
    Hook,
    HookContext,
    HookKind,
    HookRegistry,
    HookResult,
)
from polaris_core.hooks.claim_gate import EmittedClaim
from polaris_core.memory import Evidence, ProvenanceLedger


class _RecordHook(Hook):
    def __init__(self, name: str, ok: bool = True, kinds=(HookKind.BEFORE_TOOL,)) -> None:
        super().__init__(name=name, kinds=tuple(kinds))
        self.ok = ok
        self.calls: list[HookContext] = []

    def run(self, ctx: HookContext) -> HookResult:
        self.calls.append(ctx)
        return HookResult(ok=self.ok, message=f"{self.name}:{self.ok}")


def test_hook_must_declare_at_least_one_kind() -> None:
    with pytest.raises(ValueError):
        _RecordHook(name="x", kinds=())


def test_registry_routes_by_kind() -> None:
    reg = HookRegistry()
    a = _RecordHook("a", kinds=(HookKind.BEFORE_TOOL,))
    b = _RecordHook("b", kinds=(HookKind.AFTER_TOOL,))
    c = _RecordHook("c", kinds=(HookKind.BEFORE_TOOL, HookKind.AFTER_TOOL))
    reg.register(a)
    reg.register(b)
    reg.register(c)
    assert {h.name for h in reg.hooks_for(HookKind.BEFORE_TOOL)} == {"a", "c"}
    assert {h.name for h in reg.hooks_for(HookKind.AFTER_TOOL)} == {"b", "c"}


def test_registry_rejects_duplicate_name() -> None:
    reg = HookRegistry()
    reg.register(_RecordHook("a"))
    with pytest.raises(ValueError):
        reg.register(_RecordHook("a"))


def test_dispatch_runs_in_registration_order() -> None:
    reg = HookRegistry()
    a = _RecordHook("a")
    b = _RecordHook("b")
    c = _RecordHook("c")
    reg.register(a)
    reg.register(b)
    reg.register(c)
    results, vetoed = reg.dispatch(HookKind.BEFORE_TOOL, payload="x")
    assert vetoed is None
    assert len(results) == 3
    assert all(r.ok for r in results)
    assert [h.calls[0].payload for h in (a, b, c)] == ["x", "x", "x"]


def test_dispatch_short_circuits_on_first_veto() -> None:
    reg = HookRegistry()
    a = _RecordHook("a")
    b_bad = _RecordHook("b", ok=False)
    c = _RecordHook("c")
    reg.register(a)
    reg.register(b_bad)
    reg.register(c)
    results, vetoed = reg.dispatch(HookKind.BEFORE_TOOL, payload="x")
    assert vetoed is b_bad
    assert len(results) == 2
    assert results[1].ok is False
    # c was not invoked
    assert len(c.calls) == 0


# --- ClaimGate ---


def _ev(kind: str = "url") -> Evidence:
    return Evidence(kind=kind, locator=f"https://example.com/{kind}", hash="h")


def test_claim_gate_passes_when_provenance_present(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    led.append(claim_id="c-1", text="t", emitted_by="m", evidence=[_ev()])
    gate = ClaimGate(led)
    res = gate.run(
        HookContext(
            kind=HookKind.BEFORE_CLAIM,
            payload=EmittedClaim(claim_id="c-1", text="t", emitted_by="m"),
        )
    )
    assert res.ok


def test_claim_gate_vetoes_when_no_provenance_row(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    gate = ClaimGate(led)
    res = gate.run(
        HookContext(
            kind=HookKind.BEFORE_CLAIM,
            payload=EmittedClaim(claim_id="missing", text="t", emitted_by="m"),
        )
    )
    assert res.ok is False
    assert "no provenance row" in res.message.lower()


def test_claim_gate_vetoes_when_evidence_empty(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    led.append(claim_id="c-1", text="t", emitted_by="m", evidence=[])
    gate = ClaimGate(led)
    res = gate.run(
        HookContext(
            kind=HookKind.BEFORE_CLAIM,
            payload=EmittedClaim(claim_id="c-1", text="t", emitted_by="m"),
        )
    )
    assert res.ok is False
    assert "zero evidence" in res.message.lower()


def test_claim_gate_vetoes_unknown_evidence_kind(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    led.append(claim_id="c-1", text="t", emitted_by="m", evidence=[_ev("rumour")])
    gate = ClaimGate(led)
    res = gate.run(
        HookContext(
            kind=HookKind.BEFORE_CLAIM,
            payload=EmittedClaim(claim_id="c-1", text="t", emitted_by="m"),
        )
    )
    assert res.ok is False
    assert "unsupported kinds" in res.message.lower()


def test_claim_gate_vetoes_wrong_payload_type(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    gate = ClaimGate(led)
    res = gate.run(
        HookContext(kind=HookKind.BEFORE_CLAIM, payload="not-an-emitted-claim")
    )
    assert res.ok is False


def test_claim_gate_require_verdict_enforced(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    led.append(claim_id="c-1", text="t", emitted_by="m", evidence=[_ev()])
    gate = ClaimGate(led, require_verdict=True)
    res = gate.run(
        HookContext(
            kind=HookKind.BEFORE_CLAIM,
            payload=EmittedClaim(claim_id="c-1", text="t", emitted_by="m"),
        )
    )
    assert res.ok is False
    assert "no reviewer verdict" in res.message.lower()

    led.append(
        claim_id="c-2",
        text="t2",
        emitted_by="m",
        evidence=[_ev()],
        verdict={"reviewer_model_id": "gpt-4o", "verdict": "supported"},
    )
    res2 = gate.run(
        HookContext(
            kind=HookKind.BEFORE_CLAIM,
            payload=EmittedClaim(claim_id="c-2", text="t2", emitted_by="m"),
        )
    )
    assert res2.ok
