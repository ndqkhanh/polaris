"""ClaimGate — block 08's marquee hook.

Invariant (block 19): every claim Polaris emits to a researcher must have
a corresponding row in the Provenance Ledger (block 06) before it is
allowed to leave the runtime.

The hook is registered for ``BEFORE_CLAIM``. The payload is a small
dataclass ``EmittedClaim`` carrying the claim id, text, and emitter id.
The hook checks the provenance ledger for a row matching ``claim_id``
and at minimum one piece of evidence; if missing, it returns
``HookResult(ok=False, ...)`` which the runtime translates into
abortion + a ``CLAIM_GATE_REJECT`` HIR event.

ClaimGate does NOT validate the *content* of the evidence — that is the
reviewer's job (block 02 cross-model audit + block 17 verifier
checklist). ClaimGate only enforces presence and structure.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..memory.provenance import ProvenanceLedger
from .base import Hook, HookContext, HookKind, HookResult


class ClaimGateError(RuntimeError):
    """Raised by callers that fail-loud on a ClaimGate veto."""


@dataclass(frozen=True)
class EmittedClaim:
    """Payload for ``BEFORE_CLAIM`` hook dispatch."""

    claim_id: str
    text: str
    emitted_by: str


class ClaimGate(Hook):
    """Enforces provenance presence on every emitted claim.

    Constructed with a ``ProvenanceLedger`` reference and (optionally)
    a list of ``allowed_kinds`` for evidence — defaults to the standard
    Phase 1b kinds (paper, url, run, artifact, snippet).
    """

    DEFAULT_ALLOWED_KINDS: frozenset[str] = frozenset(
        {"paper", "url", "run", "artifact", "snippet"}
    )

    def __init__(
        self,
        ledger: ProvenanceLedger,
        *,
        allowed_kinds: frozenset[str] | None = None,
        require_verdict: bool = False,
    ) -> None:
        super().__init__(name="claim-gate", kinds=(HookKind.BEFORE_CLAIM,))
        self.ledger = ledger
        self.allowed_kinds = allowed_kinds or self.DEFAULT_ALLOWED_KINDS
        self.require_verdict = require_verdict

    def run(self, ctx: HookContext) -> HookResult:
        payload = ctx.payload
        if not isinstance(payload, EmittedClaim):
            return HookResult(
                ok=False,
                message=(
                    "ClaimGate received non-EmittedClaim payload "
                    f"{type(payload).__name__!r}"
                ),
            )
        if not self.ledger.has(payload.claim_id):
            return HookResult(
                ok=False,
                message=(
                    f"ClaimGate veto: claim {payload.claim_id!r} has no "
                    "provenance row. Append evidence to the Provenance "
                    "Ledger before emitting."
                ),
            )
        claim = self.ledger.get(payload.claim_id)
        if not claim.evidence:
            return HookResult(
                ok=False,
                message=(
                    f"ClaimGate veto: claim {payload.claim_id!r} has a "
                    "provenance row but zero evidence entries."
                ),
            )
        bad_kinds = [
            ev.kind
            for ev in claim.evidence
            if ev.kind not in self.allowed_kinds
        ]
        if bad_kinds:
            return HookResult(
                ok=False,
                message=(
                    f"ClaimGate veto: claim {payload.claim_id!r} has "
                    f"evidence of unsupported kinds {bad_kinds!r}. "
                    f"Allowed: {sorted(self.allowed_kinds)}."
                ),
            )
        if self.require_verdict and claim.verdict is None:
            return HookResult(
                ok=False,
                message=(
                    f"ClaimGate veto: claim {payload.claim_id!r} has no "
                    "reviewer verdict and require_verdict=True."
                ),
            )
        return HookResult(ok=True, message="claim-gate: provenance present")


__all__ = ["ClaimGate", "ClaimGateError", "EmittedClaim"]
