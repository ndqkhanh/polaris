"""Polaris kernel — runtime, memory, permissions, hooks, observability, skills.

Phase 1a ships:

- ``polaris_core.models``      — provider abstraction + cross-model pair invariant
- ``polaris_core.observability`` — HIR JSONL emitter + cost ledger
- ``polaris_core.tools``       — Tool ABC + in-memory registry
- ``polaris_core.loop``        — synchronous agent loop wiring the three above

Later phases bolt on memory, permissions, hooks, and the skill engine.
"""
from __future__ import annotations

__version__ = "0.1.0"
__all__ = ["__version__"]
