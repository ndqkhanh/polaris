"""Heartbeat scheduler (v2.2 P28).

Tracks cadences for the three cycle kinds (Reflect / Consolidate /
Redirect) and surfaces which cycles are *due* at a given clock instant.
Orthogonal to the daemon's queue — a queue-full daemon still honours
heartbeats, with cycle dispatch happening *before* ``pop_next`` in
``Daemon.tick()``.

The Heartbeat is deterministic and dependency-free: it owns last-fired
timestamps per cycle, plus a callback per kind. The daemon owns the
clock (so tests can advance it without sleeping) and emits the HIR
events.

See ``POLARIS_V2_2_DEEP_RESEARCH_PLAN.md §2 P28``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

from .cycles import CycleCallback, CycleKind, CycleResult, cycle_priority, noop_callback


# Defaults match the plan's recommended cadences.
_DEFAULT_REFLECT_S: float = 600.0          # 10 minutes
_DEFAULT_CONSOLIDATE_S: float = 3600.0     # 1 hour
_DEFAULT_REDIRECT_S: float = 14400.0       # 4 hours


@dataclass
class Heartbeat:
    """Cadence-tracker for the three cycle kinds.

    All cadences are in seconds. ``0`` or a negative number disables a
    cycle kind. The first call to ``due_cycles`` after construction is
    suppressed for a cycle until its cadence elapses since
    construction — i.e. cycles do not fire on tick #1 just because
    last-fired is unset.
    """

    reflect_every_s: float = _DEFAULT_REFLECT_S
    consolidate_every_s: float = _DEFAULT_CONSOLIDATE_S
    redirect_every_s: float = _DEFAULT_REDIRECT_S

    reflect_callback: CycleCallback = field(default_factory=lambda: noop_callback(CycleKind.REFLECT))
    consolidate_callback: CycleCallback = field(default_factory=lambda: noop_callback(CycleKind.CONSOLIDATE))
    redirect_callback: CycleCallback = field(default_factory=lambda: noop_callback(CycleKind.REDIRECT))

    # Last-fired timestamps; defaulted to "now" at construction so the
    # first cycle does not fire instantly on the very first tick.
    _last_fired: dict[CycleKind, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Defer initialisation until first ``due_cycles`` so the user
        # can construct the Heartbeat before the daemon clock exists.
        if not self._last_fired:
            self._last_fired = {}

    @property
    def cadences(self) -> dict[CycleKind, float]:
        return {
            CycleKind.REFLECT: self.reflect_every_s,
            CycleKind.CONSOLIDATE: self.consolidate_every_s,
            CycleKind.REDIRECT: self.redirect_every_s,
        }

    def callback_for(self, kind: CycleKind) -> CycleCallback:
        return {
            CycleKind.REFLECT: self.reflect_callback,
            CycleKind.CONSOLIDATE: self.consolidate_callback,
            CycleKind.REDIRECT: self.redirect_callback,
        }[kind]

    def is_enabled(self, kind: CycleKind) -> bool:
        return self.cadences[kind] > 0.0

    def seed(self, now_ts: float) -> None:
        """Anchor the last-fired clock for every enabled cycle.

        Call this once when the daemon starts. After seeding, cycles
        only fire after their cadence has elapsed since ``now_ts``.
        """
        for kind, cadence in self.cadences.items():
            if cadence > 0.0:
                self._last_fired.setdefault(kind, now_ts)

    def due_cycles(self, now_ts: float) -> list[CycleKind]:
        """Return the cycles whose cadence has elapsed at ``now_ts``.

        Auto-seeds on first call. The result is ordered by priority
        (REDIRECT > REFLECT > CONSOLIDATE) so the daemon can dispatch
        in the returned order without resorting.
        """
        if not self._last_fired:
            self.seed(now_ts)
        out: list[CycleKind] = []
        for kind, cadence in self.cadences.items():
            if cadence <= 0.0:
                continue
            last = self._last_fired.get(kind)
            if last is None:
                continue
            if now_ts - last + 1e-9 >= cadence:
                out.append(kind)
        out.sort(key=cycle_priority, reverse=True)
        return out

    def mark_fired(self, kind: CycleKind, now_ts: float) -> None:
        self._last_fired[kind] = now_ts

    def time_until_next(self, now_ts: float) -> float:
        """Seconds until the *next* due cycle (any kind).

        Returns ``math.inf`` when all cycles are disabled. Useful for
        sleep-aware tick loops that want to wake exactly when the next
        cycle is due.
        """
        if not self._last_fired:
            self.seed(now_ts)
        deltas: list[float] = []
        for kind, cadence in self.cadences.items():
            if cadence <= 0.0:
                continue
            last = self._last_fired.get(kind, now_ts)
            deltas.append(max(0.0, cadence - (now_ts - last)))
        return min(deltas) if deltas else math.inf


def fire_cycle(heartbeat: Heartbeat, kind: CycleKind, program_dir: Path,
               now_ts: float) -> CycleResult:
    """Run the callback for ``kind`` and stamp the heartbeat.

    Exceptions inside a callback do not propagate — they are returned
    as ``CycleResult(ok=False, detail=repr(exc))``. The daemon's HIR
    emitter is the right place to surface the failure.
    """
    cb = heartbeat.callback_for(kind)
    try:
        result = cb(program_dir)
        if not isinstance(result, CycleResult):  # defensive coercion
            result = CycleResult(kind=kind, ok=True, detail=str(result))
    except Exception as exc:                     # noqa: BLE001 — surface as data
        result = CycleResult(kind=kind, ok=False, detail=repr(exc))
    heartbeat.mark_fired(kind, now_ts)
    return result


__all__ = ["Heartbeat", "fire_cycle"]
