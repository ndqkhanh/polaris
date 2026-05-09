"""Polaris observability — typed HIR event stream + cost ledger.

Two surfaces:

- ``HIREmitter`` writes JSONL events under a session directory; every
  event has a stable ``HIREventKind`` and a redacted payload.
- ``CostLedger`` tracks per-call cost so per-program budget caps
  (block 15) have ground truth.
"""
from __future__ import annotations

from .cost import CostEntry, CostLedger
from .hir import HIREmitter, HIREvent, HIREventKind, redact

__all__ = [
    "CostEntry",
    "CostLedger",
    "HIREmitter",
    "HIREvent",
    "HIREventKind",
    "redact",
]
