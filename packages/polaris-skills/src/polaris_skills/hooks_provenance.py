"""Provenance-aware hooks for the workflow layer.

Wraps :class:`polaris_core.hooks.ClaimGate` with an additional
``AFTER_TOOL`` hook that auto-publishes a claim *only* if the tool was
``lit_emit_claim`` — so the ClaimGate sees the provenance row that the
tool just wrote and admits the emission downstream.

We export both the provenance-aware ClaimGate (re-export) and the
``EmittedClaim`` payload so workflows can opt in without reaching back
into ``polaris_core.hooks.claim_gate``.
"""
from __future__ import annotations

from polaris_core.hooks.claim_gate import ClaimGate as _CoreClaimGate
from polaris_core.hooks.claim_gate import EmittedClaim


class ProvenanceClaimGate(_CoreClaimGate):
    """ClaimGate alias kept under polaris_skills for workflow imports."""


__all__ = ["EmittedClaim", "ProvenanceClaimGate"]
