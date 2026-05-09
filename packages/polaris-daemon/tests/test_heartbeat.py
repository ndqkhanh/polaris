"""Heartbeat scheduler tests (v2.2 P28).

Covers:
- Cadence-based due-cycle detection.
- Priority ordering when multiple cycles fire on the same tick.
- Heartbeat fires *before* pop_next (queue-full case).
- HIR events emitted with the right kinds.
- Daemon counters update correctly.
- Heartbeat is opt-in: a daemon constructed without one behaves
  identically to v2.1.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from polaris_core.permissions import (
    ActionKind,
    PermissionBridge,
    PermissionMode,
)
from polaris_daemon import (
    CycleKind,
    CycleResult,
    Daemon,
    Heartbeat,
    ScheduledTask,
    TaskPriority,
    TaskQueue,
)


def _bridge_with_daemon_approved() -> PermissionBridge:
    return PermissionBridge(
        mode=PermissionMode.NORMAL,
        pre_approved_kinds=frozenset({ActionKind.DAEMON_START}),
    )


class _Clock:
    """Manually-advanced clock for deterministic tests."""

    def __init__(self, t0: float = 1_000.0) -> None:
        self.t = float(t0)

    def __call__(self) -> float:
        return self.t

    def advance(self, dt: float) -> None:
        self.t += float(dt)


def _read_events(program_dir: Path) -> list[dict[str, Any]]:
    events_file = program_dir / ".polaris" / "events" / "events.jsonl"
    if not events_file.exists():
        return []
    out: list[dict[str, Any]] = []
    for line in events_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


# --- Heartbeat unit tests ---------------------------------------------------


def test_heartbeat_due_cycles_empty_until_cadence_elapses() -> None:
    hb = Heartbeat(reflect_every_s=10.0, consolidate_every_s=100.0,
                   redirect_every_s=1000.0)
    hb.seed(now_ts=0.0)
    assert hb.due_cycles(now_ts=0.0) == []
    assert hb.due_cycles(now_ts=5.0) == []


def test_heartbeat_reflect_fires_at_cadence() -> None:
    hb = Heartbeat(reflect_every_s=10.0, consolidate_every_s=100.0,
                   redirect_every_s=1000.0)
    hb.seed(now_ts=0.0)
    assert hb.due_cycles(now_ts=10.0) == [CycleKind.REFLECT]


def test_heartbeat_priority_order_redirect_first() -> None:
    hb = Heartbeat(reflect_every_s=10.0, consolidate_every_s=10.0,
                   redirect_every_s=10.0)
    hb.seed(now_ts=0.0)
    due = hb.due_cycles(now_ts=10.0)
    assert due == [CycleKind.REDIRECT, CycleKind.REFLECT, CycleKind.CONSOLIDATE]


def test_heartbeat_disabled_cycle_never_fires() -> None:
    hb = Heartbeat(reflect_every_s=0.0, consolidate_every_s=10.0,
                   redirect_every_s=0.0)
    hb.seed(now_ts=0.0)
    assert hb.due_cycles(now_ts=10_000.0) == [CycleKind.CONSOLIDATE]


def test_heartbeat_mark_fired_resets_clock() -> None:
    hb = Heartbeat(reflect_every_s=10.0, consolidate_every_s=100.0,
                   redirect_every_s=1000.0)
    hb.seed(now_ts=0.0)
    assert hb.due_cycles(now_ts=10.0) == [CycleKind.REFLECT]
    hb.mark_fired(CycleKind.REFLECT, now_ts=10.0)
    assert hb.due_cycles(now_ts=15.0) == []
    assert hb.due_cycles(now_ts=20.0) == [CycleKind.REFLECT]


def test_heartbeat_time_until_next() -> None:
    hb = Heartbeat(reflect_every_s=10.0, consolidate_every_s=100.0,
                   redirect_every_s=1000.0)
    hb.seed(now_ts=0.0)
    assert hb.time_until_next(now_ts=0.0) == pytest.approx(10.0)
    assert hb.time_until_next(now_ts=4.0) == pytest.approx(6.0)


# --- Daemon integration tests -----------------------------------------------


def test_daemon_without_heartbeat_unchanged(tmp_path: Path) -> None:
    """Heartbeat is opt-in; absent, daemon behaves like v2.1."""
    queue = TaskQueue(tmp_path)
    daemon = Daemon(
        tmp_path, queue, workflows={},
        bridge=_bridge_with_daemon_approved(),
    )
    daemon.start()
    assert daemon.tick() == "idle"
    assert daemon.result.heartbeat_cycles == 0


def test_heartbeat_fires_before_pop_next(tmp_path: Path) -> None:
    """A queue-full daemon still honours heartbeats on every tick."""
    queue = TaskQueue(tmp_path)
    queue.enqueue(
        ScheduledTask(task_id="t1", workflow="echo",
                      arguments={"msg": "hi"}, priority=TaskPriority.NORMAL)
    )
    queue.enqueue(
        ScheduledTask(task_id="t2", workflow="echo",
                      arguments={"msg": "ho"}, priority=TaskPriority.NORMAL)
    )

    def echo(_p: Path, args: dict[str, Any]) -> str:
        return f"echoed: {args['msg']}"

    fired_by: list[CycleKind] = []

    def reflect_cb(_p: Path) -> CycleResult:
        fired_by.append(CycleKind.REFLECT)
        return CycleResult(kind=CycleKind.REFLECT, ok=True, notes=1)

    clock = _Clock(t0=0.0)
    hb = Heartbeat(reflect_every_s=5.0, consolidate_every_s=0.0,
                   redirect_every_s=0.0, reflect_callback=reflect_cb)

    daemon = Daemon(
        tmp_path, queue, workflows={"echo": echo},
        bridge=_bridge_with_daemon_approved(),
        heartbeat=hb, clock=clock,
    )
    daemon.start()                          # seeds heartbeat at t=0
    # First tick: cadence not yet elapsed; no cycle fires; queue tick runs.
    status = daemon.tick()
    assert status.startswith("echoed")
    assert daemon.result.tasks_run == 1
    assert daemon.result.heartbeat_cycles == 0
    # Advance past cadence; next tick fires Reflect *before* popping t2.
    clock.advance(6.0)
    status = daemon.tick()
    assert status == "heartbeat:reflect"
    assert daemon.result.heartbeat_cycles == 1
    assert fired_by == [CycleKind.REFLECT]
    # Queue not popped on heartbeat tick.
    assert queue.queued()                   # t2 still queued


def test_heartbeat_priority_redirect_over_reflect(tmp_path: Path) -> None:
    queue = TaskQueue(tmp_path)
    sequence: list[CycleKind] = []

    def cb_factory(kind: CycleKind):
        def _cb(_p: Path) -> CycleResult:
            sequence.append(kind)
            return CycleResult(kind=kind, ok=True)
        return _cb

    clock = _Clock(t0=0.0)
    hb = Heartbeat(
        reflect_every_s=10.0, consolidate_every_s=10.0, redirect_every_s=10.0,
        reflect_callback=cb_factory(CycleKind.REFLECT),
        consolidate_callback=cb_factory(CycleKind.CONSOLIDATE),
        redirect_callback=cb_factory(CycleKind.REDIRECT),
    )
    daemon = Daemon(
        tmp_path, queue, workflows={},
        bridge=_bridge_with_daemon_approved(),
        heartbeat=hb, clock=clock,
    )
    daemon.start()
    clock.advance(11.0)                     # all three due
    status = daemon.tick()
    # Highest-priority status is returned; all three fired.
    assert status == "heartbeat:redirect"
    assert sequence == [CycleKind.REDIRECT, CycleKind.REFLECT, CycleKind.CONSOLIDATE]
    assert daemon.result.heartbeat_cycles == 3


def test_heartbeat_emits_start_and_end_events(tmp_path: Path) -> None:
    queue = TaskQueue(tmp_path)

    def cb(_p: Path) -> CycleResult:
        return CycleResult(kind=CycleKind.CONSOLIDATE, ok=True, created_skills=2)

    clock = _Clock(t0=0.0)
    hb = Heartbeat(reflect_every_s=0.0, consolidate_every_s=5.0,
                   redirect_every_s=0.0, consolidate_callback=cb)
    daemon = Daemon(
        tmp_path, queue, workflows={},
        bridge=_bridge_with_daemon_approved(),
        heartbeat=hb, clock=clock,
    )
    daemon.start()
    clock.advance(6.0)
    daemon.tick()

    events = _read_events(tmp_path)
    kinds = [e["kind"] for e in events]
    assert "Heartbeat.consolidate.start" in kinds
    assert "Heartbeat.consolidate.end" in kinds
    end_event = next(e for e in events if e["kind"] == "Heartbeat.consolidate.end")
    assert end_event["payload"]["created_skills"] == 2
    assert end_event["payload"]["ok"] is True


def test_heartbeat_callback_exception_marked_failed(tmp_path: Path) -> None:
    """A callback that raises is recorded as ``ok=False`` without crashing."""
    queue = TaskQueue(tmp_path)

    def bad(_p: Path) -> CycleResult:
        raise RuntimeError("bang")

    clock = _Clock(t0=0.0)
    hb = Heartbeat(reflect_every_s=5.0, consolidate_every_s=0.0,
                   redirect_every_s=0.0, reflect_callback=bad)
    daemon = Daemon(
        tmp_path, queue, workflows={},
        bridge=_bridge_with_daemon_approved(),
        heartbeat=hb, clock=clock,
    )
    daemon.start()
    clock.advance(6.0)
    status = daemon.tick()
    assert status.startswith("heartbeat:reflect:error:")
    assert daemon.result.heartbeat_cycles == 1
    assert daemon.result.heartbeat_failures == 1


def test_heartbeat_does_not_fire_on_first_tick_after_start(tmp_path: Path) -> None:
    """Cadence is anchored at start(); cycles must wait at least one cadence."""
    queue = TaskQueue(tmp_path)
    fired = []

    def cb(_p: Path) -> CycleResult:
        fired.append("reflect")
        return CycleResult(kind=CycleKind.REFLECT, ok=True)

    clock = _Clock(t0=0.0)
    hb = Heartbeat(reflect_every_s=10.0, consolidate_every_s=0.0,
                   redirect_every_s=0.0, reflect_callback=cb)
    daemon = Daemon(
        tmp_path, queue, workflows={},
        bridge=_bridge_with_daemon_approved(),
        heartbeat=hb, clock=clock,
    )
    daemon.start()
    clock.advance(0.001)
    daemon.tick()
    assert fired == []
