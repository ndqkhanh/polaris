"""Polaris hooks — block 08.

Generic before/after dispatch bus + the ClaimGate hook that enforces
provenance on every emitted claim.

Public API:

    from polaris_core.hooks import (
        Hook,
        HookKind,
        HookContext,
        HookResult,
        HookRegistry,
        ClaimGate,
        ClaimGateError,
    )
"""
from __future__ import annotations

from .base import Hook, HookContext, HookKind, HookResult
from .claim_gate import ClaimGate, ClaimGateError
from .registry import HookRegistry

__all__ = [
    "ClaimGate",
    "ClaimGateError",
    "Hook",
    "HookContext",
    "HookKind",
    "HookRegistry",
    "HookResult",
]
