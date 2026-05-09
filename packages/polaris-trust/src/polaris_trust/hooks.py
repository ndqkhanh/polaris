"""ClaimGate trust-gate hook — refuses claims grounded only in RED tiers.

Composes with the existing :class:`polaris_core.hooks.ClaimGate` rather
than replacing it: the trust gate runs *after* ClaimGate accepts the
provenance row, and rejects the claim if every evidence row carries a
``RED-*`` trust_tier.

P24 also surfaces :class:`TrustGateError` so callers can fail loud.
"""
from __future__ import annotations

from polaris_core.hooks import Hook, HookContext, HookKind, HookResult
from polaris_core.hooks.claim_gate import EmittedClaim
from polaris_core.memory.provenance import ProvenanceLedger

from .tiers import TrustTier


class TrustGateError(RuntimeError):
    """Raised when a TrustGateHook veto needs to fail loud."""


class TrustGateHook(Hook):
    """Refuse a claim whose evidence is exclusively RED-tier.

    The hook also flags claims whose only evidence is ``T3-*`` so the
    runtime can mark them as speculative downstream — see
    ``BL-EVIDENCE-T3-ONLY`` in the v2.1 plan §3 P24.
    """

    def __init__(self, ledger: ProvenanceLedger) -> None:
        super().__init__(name="trust-gate", kinds=(HookKind.BEFORE_CLAIM,))
        self.ledger = ledger

    def run(self, ctx: HookContext) -> HookResult:
        payload = ctx.payload
        if not isinstance(payload, EmittedClaim):
            return HookResult(ok=True, message="trust-gate: skipped (non-claim payload)")
        if not self.ledger.has(payload.claim_id):
            # Defer to the existing ClaimGate veto.
            return HookResult(ok=True, message="trust-gate: skipped (no provenance row)")
        claim = self.ledger.get(payload.claim_id)
        if not claim.evidence:
            return HookResult(ok=True, message="trust-gate: skipped (no evidence)")

        tiers = [self._coerce(e.trust_tier) for e in claim.evidence]
        all_red = tiers and all(t.is_red for t in tiers)
        if all_red:
            return HookResult(
                ok=False,
                message=(
                    f"BL-EVIDENCE-RETRACTED: claim {payload.claim_id!r} is "
                    "grounded only in RED-tier evidence (retracted / predatory). "
                    "Provide at least one Tier-1 or Tier-2 source before "
                    "emitting."
                ),
            )
        only_t3 = tiers and all(t.is_speculative for t in tiers)
        if only_t3:
            return HookResult(
                ok=True,
                message=(
                    f"BL-EVIDENCE-T3-ONLY: claim {payload.claim_id!r} is "
                    "grounded only in T3 evidence; surfacing as speculative."
                ),
            )
        return HookResult(ok=True, message="trust-gate: ok")

    @staticmethod
    def _coerce(value: str) -> TrustTier:
        try:
            return TrustTier(value)
        except ValueError:
            return TrustTier.LEGACY


__all__ = ["TrustGateError", "TrustGateHook"]
