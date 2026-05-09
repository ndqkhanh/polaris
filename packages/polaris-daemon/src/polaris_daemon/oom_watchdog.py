"""P22.5 — OOM-adaptive iteration cap.

Closes the V2 P39–P41 gap. Hooks ``psutil.Process().memory_info().rss``;
when RSS crosses ``threshold_pct`` of the host/cgroup limit, the watchdog:

1. Shrinks ``AdaptiveCap.max_iterations`` for the next task.
2. Fires the deep-consolidate cycle out-of-band to reclaim memory.
3. Writes a directive entry so an operator notices.

The cap is exposed as a thread-safe shared object; workflows read
``cap.current_max_iterations()`` at the top of their loop and respect it.
"""
from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from harness_eternal import Cycle, DirectiveFile, HeartbeatScheduler

try:  # psutil is the right tool but we tolerate its absence in tests
    import psutil
except ImportError:  # pragma: no cover — test envs without psutil
    psutil = None  # type: ignore[assignment]


@dataclass
class AdaptiveCap:
    """Thread-safe shared cap that workflows read each iteration."""

    initial_max_iterations: int = 10
    floor_max_iterations: int = 2
    shrink_factor: float = 0.5
    _current: int = field(init=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)

    def __post_init__(self) -> None:
        self._current = self.initial_max_iterations

    def current_max_iterations(self) -> int:
        with self._lock:
            return self._current

    def shrink(self) -> int:
        with self._lock:
            new = max(
                self.floor_max_iterations,
                int(self._current * self.shrink_factor),
            )
            self._current = new
            return new

    def reset(self) -> None:
        with self._lock:
            self._current = self.initial_max_iterations


# ---------------------------------------------------------------------------
# Memory probe — pluggable for tests
# ---------------------------------------------------------------------------


MemoryProbe = Callable[[], tuple[int, int]]
"""``(rss_bytes, limit_bytes)`` — current process RSS and the active limit."""


def _read_cgroup_v2_limit() -> int | None:
    path = Path("/sys/fs/cgroup/memory.max")
    if not path.exists():
        return None
    try:
        text = path.read_text().strip()
    except OSError:
        return None
    if text == "max":
        return None
    try:
        return int(text)
    except ValueError:
        return None


def default_memory_probe() -> tuple[int, int]:
    """Real probe — ``psutil`` for RSS, cgroup-v2 then host total for limit."""
    if psutil is None:  # pragma: no cover
        return (0, 1)
    rss = psutil.Process().memory_info().rss
    limit = _read_cgroup_v2_limit() or psutil.virtual_memory().total
    return (rss, limit)


# ---------------------------------------------------------------------------
# The watchdog cycle
# ---------------------------------------------------------------------------


@dataclass
class OOMWatchdog:
    cap: AdaptiveCap
    directive: DirectiveFile
    threshold_pct: float = 0.80
    consolidate_trigger: Callable[[], None] | None = None
    probe: MemoryProbe = default_memory_probe
    # ``-inf`` so the very first alarm always passes the cooldown check;
    # ``time.monotonic()`` is process-relative on some platforms (macOS),
    # so a default of 0.0 would block the first alarm at process start.
    _last_alarm: float = field(default=float("-inf"), init=False)
    _alarm_cooldown_s: float = 300.0  # don't spam the directive file

    def check_and_react(self) -> dict:
        """Return a structured event for tests + telemetry."""
        rss, limit = self.probe()
        if limit <= 0:
            return {"status": "no_limit"}
        ratio = rss / limit
        event = {
            "rss_bytes": rss,
            "limit_bytes": limit,
            "ratio": ratio,
            "threshold": self.threshold_pct,
        }
        if ratio < self.threshold_pct:
            event["status"] = "ok"
            return event

        new_cap = self.cap.shrink()
        event["status"] = "shrunk"
        event["new_cap"] = new_cap

        # Trigger the deep cycle out-of-band (best effort).
        if self.consolidate_trigger is not None:
            try:
                self.consolidate_trigger()
                event["consolidate_fired"] = True
            except Exception as exc:  # noqa: BLE001
                event["consolidate_error"] = repr(exc)

        # Throttle directive-file writes so a sustained-high-RSS condition
        # does not flood the inbox.
        now = time.monotonic()
        if now - self._last_alarm >= self._alarm_cooldown_s:
            self.directive.append(kind="oom_pressure", payload=event)
            self._last_alarm = now
            event["alarm_written"] = True
        return event


def register_oom_watchdog(
    *,
    scheduler: HeartbeatScheduler,
    watchdog: OOMWatchdog,
    cadence_s: float = 60.0,
) -> None:
    """Register the watchdog as a heartbeat cycle.

    Cadence defaults to once per minute — frequent enough to catch a runaway
    workflow before the OS OOM-killer does, cheap enough to be free.
    """

    def _fire() -> None:
        watchdog.check_and_react()

    scheduler.register(
        Cycle(name="polaris.oom_watchdog", cadence_s=cadence_s, fn=_fire)
    )
