"""Polaris autonomous daemon — block 13.

Long-running scheduler that drives the full research lifecycle without
constant operator attention. The CLI launches one daemon per program;
each tick it:

1. Reads the program's task queue from disk.
2. Picks the highest-priority due task.
3. Dispatches the matching workflow.
4. Records the outcome + emits HIR events.
5. If the queue is empty, runs an *idle* tick (housekeeping +
   self-evolve check).

Public API:

    from polaris_daemon import (
        Daemon,
        ScheduledTask,
        TaskPriority,
        TaskQueue,
        TaskStatus,
        IdlePolicy,
        DaemonResult,
    )
"""
from __future__ import annotations

__version__ = "0.1.0"

from .cycles import CycleCallback, CycleKind, CycleResult, noop_callback
from .daemon import Daemon, DaemonResult, IdlePolicy
from .heartbeat import Heartbeat
from .queue import (
    ScheduledTask,
    TaskPriority,
    TaskQueue,
    TaskStatus,
)

__all__ = [
    "CycleCallback",
    "CycleKind",
    "CycleResult",
    "Daemon",
    "DaemonResult",
    "Heartbeat",
    "IdlePolicy",
    "ScheduledTask",
    "TaskPriority",
    "TaskQueue",
    "TaskStatus",
    "noop_callback",
    "__version__",
]
