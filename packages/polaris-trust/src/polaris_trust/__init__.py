"""Polaris trust tiering, retraction watch, replication tracking (P24).

v0.2.0 ships:

- :class:`TrustTier` — closed enum of tier labels.
- :class:`RetractionWatchDB` — JSONL-backed retracted-DOI index.
- :class:`AuthoritySignals` — venue-tier + author h-index lookups.
- :class:`ReplicationTracker` — replication-paper detection.
- :func:`apply_trust_label` — populate ``Evidence.trust_tier`` from
  the active overlays.
- :class:`TrustGateHook` — block 08 / ClaimGate hook that refuses
  claims grounded only in ``RED-*`` evidence.

See [`docs/research/p24-trust-tiering-retractions.md`](../../../../docs/research/p24-trust-tiering-retractions.md).
"""
from __future__ import annotations

from .authority import AuthoritySignals
from .claim_label import apply_trust_label
from .hooks import TrustGateHook
from .replication import ReplicationTracker
from .retractions import RetractionWatchDB
from .tiers import TrustTier

__version__ = "0.2.0"
__all__ = [
    "AuthoritySignals",
    "ReplicationTracker",
    "RetractionWatchDB",
    "TrustGateHook",
    "TrustTier",
    "__version__",
    "apply_trust_label",
]
