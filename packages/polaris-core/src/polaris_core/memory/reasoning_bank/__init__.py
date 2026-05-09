"""Reasoning Bank — block 05.

Small heuristics distilled from past sessions: "when faced with X, prefer
Y because Z". Each entry has a score that's nudged up on success, down
on failure, so over time the bank captures domain-specific intuition.
"""
from __future__ import annotations

from .store import ReasoningBank, ReasoningEntry

__all__ = ["ReasoningBank", "ReasoningEntry"]
