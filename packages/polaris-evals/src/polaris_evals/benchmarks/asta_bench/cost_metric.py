"""AstaBench cost-axis metric (P36).

AstaBench publishes 16 leaderboards including a *cost-efficiency*
axis: tasks-per-dollar and tasks-per-wall-time. The Polaris harness
tracks both deterministically.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class CostMeter:
    """Wall-time + USD tracker."""

    started_ts: float = 0.0
    finished_ts: float = 0.0
    usd_total: float = 0.0
    task_count: int = 0
    _running: bool = field(default=False, repr=False)

    def start(self) -> None:
        self.started_ts = time.time()
        self._running = True

    def stop(self) -> None:
        if self._running:
            self.finished_ts = time.time()
            self._running = False

    def add_task(self, *, usd: float = 0.0) -> None:
        self.task_count += 1
        self.usd_total += float(usd)

    def report(self) -> "CostReport":
        if self._running:
            self.stop()
        wall = max(0.0, self.finished_ts - self.started_ts)
        return CostReport(
            wall_seconds=wall,
            usd_total=self.usd_total,
            task_count=self.task_count,
            tasks_per_second=(self.task_count / wall) if wall > 0 else 0.0,
            tasks_per_dollar=(
                self.task_count / self.usd_total
                if self.usd_total > 0 else float("inf") if self.task_count > 0 else 0.0
            ),
        )


@dataclass(frozen=True)
class CostReport:
    """Cost-axis snapshot."""

    wall_seconds: float
    usd_total: float
    task_count: int
    tasks_per_second: float
    tasks_per_dollar: float


__all__ = ["CostMeter", "CostReport"]
