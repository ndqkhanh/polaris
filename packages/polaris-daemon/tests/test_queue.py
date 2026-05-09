"""Phase 7a: TaskQueue tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_daemon import (
    ScheduledTask,
    TaskPriority,
    TaskQueue,
    TaskStatus,
)


def test_enqueue_and_pop_returns_highest_priority(tmp_path: Path) -> None:
    q = TaskQueue(tmp_path)
    q.enqueue(ScheduledTask(task_id="a", workflow="w", priority=TaskPriority.LOW))
    q.enqueue(ScheduledTask(task_id="b", workflow="w", priority=TaskPriority.CRITICAL))
    q.enqueue(ScheduledTask(task_id="c", workflow="w", priority=TaskPriority.NORMAL))

    first = q.pop_next()
    assert first is not None
    assert first.task_id == "b"
    assert first.status is TaskStatus.RUNNING


def test_enqueue_duplicate_raises(tmp_path: Path) -> None:
    q = TaskQueue(tmp_path)
    q.enqueue(ScheduledTask(task_id="a", workflow="w"))
    with pytest.raises(ValueError):
        q.enqueue(ScheduledTask(task_id="a", workflow="w"))


def test_mark_done_persists(tmp_path: Path) -> None:
    q = TaskQueue(tmp_path)
    q.enqueue(ScheduledTask(task_id="a", workflow="w"))
    t = q.pop_next()
    assert t is not None
    q.mark_done("a")
    assert q.get("a").status is TaskStatus.DONE


def test_requeue_returns_to_queued(tmp_path: Path) -> None:
    q = TaskQueue(tmp_path)
    q.enqueue(ScheduledTask(task_id="a", workflow="w"))
    q.pop_next()
    q.requeue("a")
    assert q.get("a").status is TaskStatus.QUEUED


def test_pop_next_returns_none_when_empty(tmp_path: Path) -> None:
    q = TaskQueue(tmp_path)
    assert q.pop_next() is None


def test_queue_replays_from_disk(tmp_path: Path) -> None:
    q1 = TaskQueue(tmp_path)
    q1.enqueue(ScheduledTask(task_id="x", workflow="w", priority=TaskPriority.HIGH))
    q1.enqueue(ScheduledTask(task_id="y", workflow="w"))
    q1.pop_next()  # pops "x"
    q2 = TaskQueue(tmp_path)
    assert q2.has("x") and q2.has("y")
    assert q2.get("x").status is TaskStatus.RUNNING
    next_y = q2.pop_next()
    assert next_y is not None and next_y.task_id == "y"
