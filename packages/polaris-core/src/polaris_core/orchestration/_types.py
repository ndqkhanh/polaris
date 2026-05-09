"""Shared types for the orchestration package.

Lives in its own module so leaf modules (proximity, evolution, debate,
meta_review) can import the dataclasses without pulling in
``tournament`` and creating an import cycle.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Hypothesis:
    """One candidate hypothesis competing in the tournament."""

    hypothesis_id: str
    claim: str
    evidence_ids: tuple[str, ...] = ()
    generation: int = 0
    ancestor_id: str = ""
    extra: dict[str, Any] = field(default_factory=dict, compare=False, hash=False)


@dataclass
class HypothesisPool:
    """Append-add, dedupe-by-id pool of hypotheses."""

    hypotheses: dict[str, Hypothesis] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.hypotheses)

    def add(self, h: Hypothesis) -> None:
        if h.hypothesis_id in self.hypotheses:
            raise ValueError(f"hypothesis already in pool: {h.hypothesis_id}")
        self.hypotheses[h.hypothesis_id] = h

    def all(self) -> tuple[Hypothesis, ...]:
        return tuple(self.hypotheses.values())

    def get(self, hypothesis_id: str) -> Hypothesis:
        return self.hypotheses[hypothesis_id]


__all__ = ["Hypothesis", "HypothesisPool"]
