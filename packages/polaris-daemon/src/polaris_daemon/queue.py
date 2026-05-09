"""On-disk task queue for the daemon.

Tasks are stored in a JSONL file (``daemon-queue.jsonl``) so the daemon
can be killed and restarted without losing state. The queue is a
simple priority list — we keep it tiny on purpose; a real daemon
swaps in a proper persistent queue when scale demands it.
"""
from __future__ import annotations

import enum
import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any


class TaskPriority(str, enum.Enum):
    """Highest first when popping."""

    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"
    BACKGROUND = "background"


_PRIO_ORDER: dict[TaskPriority, int] = {
    TaskPriority.CRITICAL: 0,
    TaskPriority.HIGH: 1,
    TaskPriority.NORMAL: 2,
    TaskPriority.LOW: 3,
    TaskPriority.BACKGROUND: 4,
}


class TaskStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ScheduledTask:
    """One unit of autonomous work for the daemon to dispatch."""

    task_id: str
    workflow: str             # e.g. "research-lit", "experiment-lifecycle"
    arguments: dict[str, Any] = field(default_factory=dict)
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.QUEUED
    created_ts: float = 0.0
    last_attempt_ts: float = 0.0
    attempts: int = 0
    last_error: str = ""

    def to_row(self) -> dict[str, Any]:
        row = asdict(self)
        row["priority"] = self.priority.value
        row["status"] = self.status.value
        return row

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> ScheduledTask:
        return cls(
            task_id=row["task_id"],
            workflow=row["workflow"],
            arguments=dict(row.get("arguments", {})),
            priority=TaskPriority(row.get("priority", "normal")),
            status=TaskStatus(row.get("status", "queued")),
            created_ts=float(row.get("created_ts", 0.0)),
            last_attempt_ts=float(row.get("last_attempt_ts", 0.0)),
            attempts=int(row.get("attempts", 0)),
            last_error=str(row.get("last_error", "")),
        )


class TaskQueue:
    """File-backed priority queue. NOT thread-safe across processes."""

    def __init__(self, program_dir: Path | str) -> None:
        self._dir = Path(program_dir) / ".polaris"
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path = self._dir / "daemon-queue.jsonl"
        self._tasks: dict[str, ScheduledTask] = {}
        self._lock = Lock()
        self._load()

    @property
    def path(self) -> Path:
        return self._path

    def __len__(self) -> int:
        return len(self._tasks)

    def enqueue(self, task: ScheduledTask) -> None:
        if task.task_id in self._tasks:
            raise ValueError(f"task {task.task_id!r} already queued")
        if task.created_ts == 0.0:
            task.created_ts = time.time()
        with self._lock:
            self._tasks[task.task_id] = task
            self._persist_row(task, op="enqueue")

    def get(self, task_id: str) -> ScheduledTask:
        return self._tasks[task_id]

    def has(self, task_id: str) -> bool:
        return task_id in self._tasks

    def all(self) -> tuple[ScheduledTask, ...]:
        return tuple(self._tasks.values())

    def queued(self) -> tuple[ScheduledTask, ...]:
        return tuple(t for t in self._tasks.values() if t.status is TaskStatus.QUEUED)

    def pop_next(self) -> ScheduledTask | None:
        """Return + mark RUNNING the highest-priority queued task."""
        candidates = [
            t for t in self._tasks.values() if t.status is TaskStatus.QUEUED
        ]
        if not candidates:
            return None
        candidates.sort(key=lambda t: (_PRIO_ORDER[t.priority], t.created_ts))
        chosen = candidates[0]
        chosen.status = TaskStatus.RUNNING
        chosen.attempts += 1
        chosen.last_attempt_ts = time.time()
        with self._lock:
            self._persist_row(chosen, op="run")
        return chosen

    def mark_done(self, task_id: str) -> None:
        with self._lock:
            task = self._tasks[task_id]
            task.status = TaskStatus.DONE
            task.last_error = ""
            self._persist_row(task, op="done")

    def mark_failed(self, task_id: str, error: str) -> None:
        with self._lock:
            task = self._tasks[task_id]
            task.status = TaskStatus.FAILED
            task.last_error = error
            self._persist_row(task, op="failed")

    def requeue(self, task_id: str) -> None:
        with self._lock:
            task = self._tasks[task_id]
            task.status = TaskStatus.QUEUED
            self._persist_row(task, op="requeue")

    def cancel(self, task_id: str) -> None:
        with self._lock:
            task = self._tasks[task_id]
            task.status = TaskStatus.CANCELLED
            self._persist_row(task, op="cancel")

    # --- internal -------------------------------------------------------

    def _persist_row(self, task: ScheduledTask, *, op: str) -> None:
        row = task.to_row() | {"_op": op}
        with self._path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, sort_keys=True))
            f.write("\n")

    def _load(self) -> None:
        if not self._path.exists():
            return
        with self._path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                row.pop("_op", None)
                task = ScheduledTask.from_row(row)
                self._tasks[task.task_id] = task


__all__ = ["ScheduledTask", "TaskPriority", "TaskQueue", "TaskStatus"]
