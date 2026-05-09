"""Phase 7a: Daemon tests."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from polaris_core.permissions import (
    ActionKind,
    PermissionBridge,
    PermissionMode,
)
from polaris_daemon import (
    Daemon,
    IdlePolicy,
    ScheduledTask,
    TaskPriority,
    TaskQueue,
    TaskStatus,
)


def _bridge_with_daemon_approved() -> PermissionBridge:
    return PermissionBridge(
        mode=PermissionMode.NORMAL,
        pre_approved_kinds=frozenset({ActionKind.DAEMON_START}),
    )


def test_daemon_start_is_bright_lined(tmp_path: Path) -> None:
    """Without HITL pre-approval, start() must raise PermissionError."""
    queue = TaskQueue(tmp_path)
    daemon = Daemon(
        tmp_path,
        queue,
        workflows={},
        permission_mode=PermissionMode.NORMAL,
    )
    with pytest.raises(PermissionError):
        daemon.start()
    assert not daemon.is_started


def test_daemon_start_succeeds_with_pre_approval(tmp_path: Path) -> None:
    queue = TaskQueue(tmp_path)
    daemon = Daemon(
        tmp_path, queue, workflows={}, bridge=_bridge_with_daemon_approved()
    )
    daemon.start()
    assert daemon.is_started


def test_daemon_runs_one_task(tmp_path: Path) -> None:
    queue = TaskQueue(tmp_path)
    queue.enqueue(
        ScheduledTask(
            task_id="t1",
            workflow="echo",
            arguments={"msg": "hi"},
            priority=TaskPriority.NORMAL,
        )
    )

    def echo(_program_dir: Path, args: dict[str, Any]) -> str:
        return f"echoed: {args['msg']}"

    daemon = Daemon(
        tmp_path,
        queue,
        workflows={"echo": echo},
        bridge=_bridge_with_daemon_approved(),
    )
    daemon.start()
    status = daemon.tick()
    assert status == "echoed: hi"
    assert queue.get("t1").status is TaskStatus.DONE
    assert daemon.result.tasks_run == 1


def test_daemon_handles_workflow_failure(tmp_path: Path) -> None:
    queue = TaskQueue(tmp_path)
    queue.enqueue(ScheduledTask(task_id="t1", workflow="boom"))

    def boom(_p: Path, _a: dict) -> str:
        raise RuntimeError("nope")

    daemon = Daemon(
        tmp_path, queue, workflows={"boom": boom},
        bridge=_bridge_with_daemon_approved(),
        max_attempts=2,
    )
    daemon.start()
    daemon.tick()
    # First attempt fails; task is requeued.
    assert queue.get("t1").status is TaskStatus.QUEUED
    daemon.tick()
    # Second attempt fails; not requeued (max_attempts reached).
    assert queue.get("t1").status is TaskStatus.FAILED
    assert daemon.result.tasks_failed == 2


def test_daemon_unknown_workflow_marks_failed(tmp_path: Path) -> None:
    queue = TaskQueue(tmp_path)
    queue.enqueue(ScheduledTask(task_id="t1", workflow="missing"))
    daemon = Daemon(
        tmp_path, queue, workflows={}, bridge=_bridge_with_daemon_approved()
    )
    daemon.start()
    status = daemon.tick()
    assert "missing" in status
    assert queue.get("t1").status is TaskStatus.FAILED


def test_daemon_idle_policy_self_evolve(tmp_path: Path) -> None:
    queue = TaskQueue(tmp_path)
    callbacks: list[Path] = []

    def cb(p: Path) -> None:
        callbacks.append(p)

    daemon = Daemon(
        tmp_path,
        queue,
        workflows={},
        bridge=_bridge_with_daemon_approved(),
        idle_policy=IdlePolicy.SELF_EVOLVE,
        idle_callback=cb,
    )
    daemon.start()
    out = daemon.tick()
    assert out == "idle:self-evolve"
    assert callbacks == [tmp_path]
    assert daemon.result.self_evolve_runs == 1
    assert daemon.result.idle_ticks == 1


def test_daemon_idle_policy_sleep_does_not_run_callback(tmp_path: Path) -> None:
    queue = TaskQueue(tmp_path)
    called: list[Path] = []

    def cb(p: Path) -> None:
        called.append(p)

    daemon = Daemon(
        tmp_path,
        queue,
        workflows={},
        bridge=_bridge_with_daemon_approved(),
        idle_policy=IdlePolicy.SLEEP,
        idle_callback=cb,
    )
    daemon.start()
    assert daemon.tick() == "idle"
    assert called == []


def test_run_until_drained_processes_everything(tmp_path: Path) -> None:
    queue = TaskQueue(tmp_path)
    for i in range(3):
        queue.enqueue(ScheduledTask(task_id=f"t{i}", workflow="ok"))

    def ok(_p: Path, _a: dict) -> str:
        return "ok"

    daemon = Daemon(
        tmp_path, queue, workflows={"ok": ok},
        bridge=_bridge_with_daemon_approved(),
    )
    daemon.start()
    result = daemon.run_until_drained(max_ticks=10)
    assert result.tasks_run == 3
    assert result.idle_ticks == 1


def test_tick_before_start_raises(tmp_path: Path) -> None:
    queue = TaskQueue(tmp_path)
    daemon = Daemon(
        tmp_path, queue, workflows={}, bridge=_bridge_with_daemon_approved()
    )
    with pytest.raises(RuntimeError):
        daemon.tick()
