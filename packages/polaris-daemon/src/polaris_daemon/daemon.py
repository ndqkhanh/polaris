"""Daemon main loop.

Synchronous, deterministic, tick-driven. Real production deployment
wraps this in ``while not stopped: daemon.tick(); sleep(interval)``;
tests call ``tick()`` directly.

The daemon's *workflow registry* maps workflow names to callables that
take the program directory + arguments dict and return a status
string. This decouples the daemon from the concrete workflow modules
in ``polaris_skills`` (which would create a circular import).
"""
from __future__ import annotations

import enum
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from polaris_core.observability import HIREmitter
from polaris_core.observability.hir import HIREventKind
from polaris_core.permissions import (
    ActionKind,
    PermissionBridge,
    PermissionMode,
    ResearchAction,
)

from .cycles import CycleKind, CycleResult
from .heartbeat import Heartbeat, fire_cycle
from .queue import ScheduledTask, TaskQueue, TaskStatus


_HEARTBEAT_HIR_KINDS: dict[CycleKind, tuple[HIREventKind, HIREventKind]] = {
    CycleKind.REFLECT: (
        HIREventKind.HEARTBEAT_REFLECT_START,
        HIREventKind.HEARTBEAT_REFLECT_END,
    ),
    CycleKind.CONSOLIDATE: (
        HIREventKind.HEARTBEAT_CONSOLIDATE_START,
        HIREventKind.HEARTBEAT_CONSOLIDATE_END,
    ),
    CycleKind.REDIRECT: (
        HIREventKind.HEARTBEAT_REDIRECT_START,
        HIREventKind.HEARTBEAT_REDIRECT_END,
    ),
}


class IdlePolicy(str, enum.Enum):
    """What the daemon does when the queue is empty."""

    SLEEP = "sleep"               # do nothing, wait for next tick
    HOUSEKEEPING = "housekeeping"  # run cleanup / journal compaction
    SELF_EVOLVE = "self_evolve"   # invoke the skill auto-creator


WorkflowFn = Callable[[Path, dict[str, Any]], str]


@dataclass
class DaemonResult:
    """Per-tick outcome."""

    ticks: int
    tasks_run: int = 0
    tasks_failed: int = 0
    idle_ticks: int = 0
    last_status: str = ""
    last_error: str = ""
    self_evolve_runs: int = 0
    heartbeat_cycles: int = 0
    heartbeat_failures: int = 0


class Daemon:
    """Synchronous tick-driven autonomous loop.

    Bright-lined: instantiation is cheap, but ``start()`` requires
    HITL approval (the bridge classifies it as ``DAEMON_START``).
    """

    def __init__(
        self,
        program_dir: Path | str,
        queue: TaskQueue,
        workflows: dict[str, WorkflowFn],
        *,
        permission_mode: PermissionMode = PermissionMode.NORMAL,
        idle_policy: IdlePolicy = IdlePolicy.SLEEP,
        idle_callback: Callable[[Path], None] | None = None,
        max_attempts: int = 3,
        bridge: PermissionBridge | None = None,
        heartbeat: Heartbeat | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._program_dir = Path(program_dir)
        self._queue = queue
        self._workflows = dict(workflows)
        self._idle_policy = idle_policy
        self._idle_callback = idle_callback
        self._max_attempts = max_attempts
        self._emitter = HIREmitter(self._program_dir / ".polaris" / "events")
        self._bridge = bridge or PermissionBridge(mode=permission_mode)
        self._heartbeat = heartbeat
        self._clock = clock
        self._started: bool = False
        self._result = DaemonResult(ticks=0)

    @property
    def result(self) -> DaemonResult:
        return self._result

    @property
    def is_started(self) -> bool:
        return self._started

    def start(self) -> None:
        """Bright-lined start. Runs the bridge before flipping the flag."""
        if self._started:
            return
        action = ResearchAction(
            kind=ActionKind.DAEMON_START,
            summary=f"start daemon for program at {self._program_dir.as_posix()}",
            target=self._program_dir.as_posix(),
        )
        decision = self._bridge.decide(action)
        self._emitter.emit(
            HIREventKind.PERMISSION_DECISION,
            {
                "action_kind": action.kind.value,
                "verdict": decision.verdict.value,
                "reason": decision.reason,
                "bright_line": (
                    decision.bright_line.code if decision.bright_line else None
                ),
            },
        )
        if decision.verdict.value != "allow":
            raise PermissionError(
                f"daemon start denied by bridge: {decision.reason}"
            )
        self._started = True
        if self._heartbeat is not None:
            self._heartbeat.seed(self._clock())
        self._emitter.emit(
            HIREventKind.AGENT_LOOP_START,
            {"event": "daemon_started", "program_dir": self._program_dir.as_posix()},
        )

    def stop(self) -> None:
        if not self._started:
            return
        self._started = False
        self._emitter.emit(
            HIREventKind.AGENT_LOOP_END,
            {"event": "daemon_stopped"},
        )

    def tick(self) -> str:
        """Run one tick. Returns the status string for the run task (or 'idle').

        Heartbeat invariant: cycle dispatch happens *before* ``pop_next``
        so a queue-full daemon still honours cadenced cycles. When one
        or more cycles fire on a tick, the tick returns the highest-
        priority cycle's status string and does NOT also pop a task —
        the next tick processes the queue normally.
        """
        if not self._started:
            raise RuntimeError("daemon: tick() called before start()")
        self._result.ticks += 1
        cycle_status = self._maybe_fire_heartbeat()
        if cycle_status is not None:
            return cycle_status
        task = self._queue.pop_next()
        if task is None:
            return self._idle_tick()
        return self._run_task(task)

    def run_until_drained(self, max_ticks: int = 100) -> DaemonResult:
        """Tick until the queue is empty or ``max_ticks`` is reached."""
        for _ in range(max_ticks):
            if not self._queue.queued():
                # one final idle tick for housekeeping
                self.tick()
                break
            self.tick()
        return self._result

    # --- internal -------------------------------------------------------

    def _run_task(self, task: ScheduledTask) -> str:
        if task.workflow not in self._workflows:
            self._queue.mark_failed(
                task.task_id, f"unknown workflow {task.workflow!r}"
            )
            self._result.tasks_failed += 1
            self._result.last_error = f"unknown workflow {task.workflow!r}"
            return self._result.last_error
        try:
            status = self._workflows[task.workflow](
                self._program_dir, dict(task.arguments)
            )
        except Exception as exc:
            self._queue.mark_failed(task.task_id, repr(exc))
            self._result.tasks_failed += 1
            self._result.last_error = repr(exc)
            self._emitter.emit(
                HIREventKind.TOOL_RESULT,
                {
                    "event": "workflow_failed",
                    "workflow": task.workflow,
                    "task_id": task.task_id,
                    "error": repr(exc),
                },
            )
            if task.attempts < self._max_attempts:
                self._queue.requeue(task.task_id)
            return self._result.last_error
        self._queue.mark_done(task.task_id)
        self._result.tasks_run += 1
        self._result.last_status = status
        self._emitter.emit(
            HIREventKind.AGENT_LOOP_END,
            {
                "event": "workflow_done",
                "workflow": task.workflow,
                "task_id": task.task_id,
                "status": status,
            },
        )
        return status

    def _maybe_fire_heartbeat(self) -> str | None:
        """Fire any due heartbeat cycles; return the highest-priority status.

        Returns ``None`` when no heartbeat is configured or no cycle is
        due. When multiple cycles are due, all of them fire (in priority
        order) and the status of the first one — the highest-priority
        — is returned. The daemon's ``DaemonResult`` accumulates counts.
        """
        if self._heartbeat is None:
            return None
        now_ts = self._clock()
        due = self._heartbeat.due_cycles(now_ts)
        if not due:
            return None
        first_status: str | None = None
        for kind in due:
            start_kind, end_kind = _HEARTBEAT_HIR_KINDS[kind]
            self._emitter.emit(start_kind, {"cycle": kind.value})
            result = fire_cycle(self._heartbeat, kind, self._program_dir, now_ts)
            self._result.heartbeat_cycles += 1
            if not result.ok:
                self._result.heartbeat_failures += 1
            self._emitter.emit(end_kind, _result_to_event(result))
            status = (
                f"heartbeat:{kind.value}"
                if result.ok
                else f"heartbeat:{kind.value}:error:{result.detail}"
            )
            if first_status is None:
                first_status = status
        return first_status

    def _idle_tick(self) -> str:
        self._result.idle_ticks += 1
        if self._idle_policy is IdlePolicy.SLEEP:
            return "idle"
        if self._idle_callback is not None:
            try:
                self._idle_callback(self._program_dir)
            except Exception as exc:
                self._emitter.emit(
                    HIREventKind.TOOL_RESULT,
                    {"event": "idle_callback_failed", "error": repr(exc)},
                )
                return f"idle:error:{exc!r}"
        if self._idle_policy is IdlePolicy.SELF_EVOLVE:
            self._result.self_evolve_runs += 1
            return "idle:self-evolve"
        return "idle:housekeeping"


def _result_to_event(result: CycleResult) -> dict[str, Any]:
    return {
        "cycle": result.kind.value,
        "ok": result.ok,
        "notes": result.notes,
        "created_skills": result.created_skills,
        "pivot_nodes": result.pivot_nodes,
        "detail": result.detail,
        **result.extra,
    }


def now_ts() -> float:
    return time.time()


def queue_task(
    queue: TaskQueue,
    *,
    task_id: str,
    workflow: str,
    arguments: dict[str, Any] | None = None,
    priority: str = "normal",
) -> ScheduledTask:
    """Convenience wrapper for the CLI / tests."""
    from .queue import TaskPriority
    task = ScheduledTask(
        task_id=task_id,
        workflow=workflow,
        arguments=dict(arguments or {}),
        priority=TaskPriority(priority),
        status=TaskStatus.QUEUED,
        created_ts=now_ts(),
    )
    queue.enqueue(task)
    return task


__all__ = [
    "Daemon",
    "DaemonResult",
    "Heartbeat",
    "IdlePolicy",
    "WorkflowFn",
    "now_ts",
    "queue_task",
]
