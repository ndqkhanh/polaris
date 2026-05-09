"""Polaris agent loop — block 01.

Public API:

    from polaris_core.loop import AgentLoop, LoopOutcome, LoopConfig

The loop ties models (block 02), tools, observability (block 16), and
later memory (block 03+) into one synchronous iterator. Phase 1a ships
the model + tool + reviewer skeleton; later phases plug in memory,
permissions, hooks, and the daemon-mode arbitrator.
"""
from __future__ import annotations

from .agent_loop import AgentLoop, LoopConfig, LoopOutcome

__all__ = ["AgentLoop", "LoopConfig", "LoopOutcome"]
