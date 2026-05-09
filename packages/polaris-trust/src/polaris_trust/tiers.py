"""Trust tier enum — stable surface for P21 evidence rows.

P24 wires the actual computation. v0.1.0 (this scaffold) ships only
the enum + the ``is_red`` / ``is_speculative`` predicates so the
ClaimGate hook can be added in P24 without re-introducing string
constants elsewhere.
"""
from __future__ import annotations

from enum import Enum


class TrustTier(str, Enum):
    """Closed taxonomy of trust labels for an Evidence row."""

    T1_PEER_REVIEWED = "T1-PEER-REVIEWED"
    T1_PREPRINT_VERIFIED = "T1-PREPRINT-VERIFIED"
    T2_PREPRINT = "T2-PREPRINT"
    T2_CODE_RELEASE = "T2-CODE-RELEASE"
    T3_DISCUSSION = "T3-DISCUSSION"
    T3_CLAIM_WITHOUT_EVIDENCE = "T3-CLAIM-WITHOUT-EVIDENCE"
    RED_RETRACTED = "RED-RETRACTED"
    RED_PREDATORY = "RED-PREDATORY"
    LEGACY = "legacy"   # v1 rows pre-dating P21 federation

    @property
    def is_red(self) -> bool:
        return self.value.startswith("RED-")

    @property
    def is_speculative(self) -> bool:
        return self.value.startswith("T3-")


__all__ = ["TrustTier"]
