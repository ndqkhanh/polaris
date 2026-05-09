"""Trust tier enum smoke tests (P24 scaffold)."""
from __future__ import annotations

from polaris_trust import TrustTier


def test_red_predicate() -> None:
    assert TrustTier.RED_RETRACTED.is_red
    assert TrustTier.RED_PREDATORY.is_red
    assert not TrustTier.T1_PEER_REVIEWED.is_red
    assert not TrustTier.LEGACY.is_red


def test_speculative_predicate() -> None:
    assert TrustTier.T3_DISCUSSION.is_speculative
    assert TrustTier.T3_CLAIM_WITHOUT_EVIDENCE.is_speculative
    assert not TrustTier.T2_PREPRINT.is_speculative
    assert not TrustTier.T1_PEER_REVIEWED.is_speculative


def test_legacy_value() -> None:
    # P21 evidence rows default to "legacy" pending P24 labelling.
    assert TrustTier.LEGACY.value == "legacy"
