# polaris-trust

Trust tiering, retraction watch, and replication tracking for the
Polaris ClaimGate (Phase 24).

This package is a **scaffold** in v0.1.0 — implementation lands in
P24. The :class:`TrustTier` enum is included as a stable surface so
P21 evidence rows can pre-populate ``trust_tier="legacy"`` without
crashing on import. See [`docs/research/p24-trust-tiering-retractions.md`](../../docs/research/p24-trust-tiering-retractions.md).
"""
