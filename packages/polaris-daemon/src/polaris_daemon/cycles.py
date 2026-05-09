"""Cycle types for the v2.2 heartbeat scheduler (P28).

CORAL ([arXiv:2604.01658](https://arxiv.org/abs/2604.01658)) shows that
long-running agents need *interruption*, not just orchestration: a
heartbeat that periodically forces three cycle kinds beats
opportunistic idle policies.

The three cycles, in priority order:

* ``REDIRECT`` — pivot the backlog when no improvement is detected.
* ``REFLECT`` — write notes to ReasoningBank.
* ``CONSOLIDATE`` — convert recent notes into skill candidates via the
  auto_creator. This is the canonical entry point for self-evolution
  in v2.2; the legacy ``IdlePolicy.SELF_EVOLVE`` path is preserved as a
  deprecation shim.
"""
from __future__ import annotations

import enum
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class CycleKind(str, enum.Enum):
    """Closed taxonomy of heartbeat cycles."""

    REFLECT = "reflect"
    CONSOLIDATE = "consolidate"
    REDIRECT = "redirect"


# Priority order — higher index fires first when multiple cycles are
# due in the same tick. Redirection wins because a backlog pivot
# changes what the other cycles should reason over.
_PRIORITY: dict[CycleKind, int] = {
    CycleKind.REDIRECT: 2,
    CycleKind.REFLECT: 1,
    CycleKind.CONSOLIDATE: 0,
}


def cycle_priority(kind: CycleKind) -> int:
    return _PRIORITY[kind]


@dataclass
class CycleResult:
    """Per-cycle outcome.

    Carries enough structured data for the daemon's HIR emitter to
    produce a useful ``HEARTBEAT_*_END`` event row.
    """

    kind: CycleKind
    ok: bool = True
    notes: int = 0                  # number of notes written (REFLECT)
    created_skills: int = 0         # number of candidate skills (CONSOLIDATE)
    pivot_nodes: int = 0            # backlog nodes touched (REDIRECT)
    detail: str = ""                # free-text status / error
    extra: dict[str, Any] = field(default_factory=dict)


CycleCallback = Callable[[Path], CycleResult]


def noop_callback(kind: CycleKind) -> CycleCallback:
    """Default callback that records a noop cycle.

    Useful for tests and for daemons that opt into heartbeats without
    yet wiring concrete cycle implementations.
    """

    def _cb(_program_dir: Path) -> CycleResult:
        return CycleResult(kind=kind, ok=True, detail="noop")

    return _cb


__all__ = [
    "CycleCallback",
    "CycleKind",
    "CycleResult",
    "cycle_priority",
    "noop_callback",
]
