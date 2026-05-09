"""P22.5 — OOM watchdog + adaptive cap."""
from __future__ import annotations

import json
from pathlib import Path

from harness_eternal import DirectiveFile, HeartbeatScheduler

from polaris_daemon.oom_watchdog import (
    AdaptiveCap,
    OOMWatchdog,
    register_oom_watchdog,
)


def test_adaptive_cap_starts_at_initial_value() -> None:
    cap = AdaptiveCap(initial_max_iterations=10)
    assert cap.current_max_iterations() == 10


def test_adaptive_cap_shrink_halves_to_floor() -> None:
    cap = AdaptiveCap(initial_max_iterations=10, floor_max_iterations=2, shrink_factor=0.5)
    assert cap.shrink() == 5
    assert cap.shrink() == 2
    # Already at floor — does not go lower.
    assert cap.shrink() == 2


def test_adaptive_cap_reset_restores_initial() -> None:
    cap = AdaptiveCap(initial_max_iterations=8)
    cap.shrink()
    cap.reset()
    assert cap.current_max_iterations() == 8


def test_watchdog_under_threshold_is_noop(tmp_path: Path) -> None:
    cap = AdaptiveCap(initial_max_iterations=10)
    directive = DirectiveFile(tmp_path / "directive.md")
    wd = OOMWatchdog(
        cap=cap,
        directive=directive,
        threshold_pct=0.80,
        probe=lambda: (1_000, 10_000),  # 10% RSS
    )
    event = wd.check_and_react()
    assert event["status"] == "ok"
    assert cap.current_max_iterations() == 10
    assert directive.read_pending() == []


def test_watchdog_over_threshold_shrinks_cap_and_writes_directive(tmp_path: Path) -> None:
    cap = AdaptiveCap(initial_max_iterations=10)
    directive = DirectiveFile(tmp_path / "directive.md")
    consolidate_calls = {"n": 0}
    wd = OOMWatchdog(
        cap=cap,
        directive=directive,
        threshold_pct=0.50,
        consolidate_trigger=lambda: consolidate_calls.__setitem__("n", consolidate_calls["n"] + 1),
        probe=lambda: (8_000, 10_000),  # 80% RSS
    )
    event = wd.check_and_react()
    assert event["status"] == "shrunk"
    assert event["new_cap"] == 5
    assert event["consolidate_fired"] is True
    assert event["alarm_written"] is True
    assert cap.current_max_iterations() == 5
    assert consolidate_calls["n"] == 1

    pending = directive.read_pending()
    assert len(pending) == 1
    assert pending[0]["kind"] == "oom_pressure"


def test_watchdog_alarm_cooldown_prevents_directive_spam(tmp_path: Path) -> None:
    cap = AdaptiveCap(initial_max_iterations=20, floor_max_iterations=1)
    directive = DirectiveFile(tmp_path / "directive.md")
    wd = OOMWatchdog(
        cap=cap,
        directive=directive,
        threshold_pct=0.50,
        probe=lambda: (9_000, 10_000),
    )
    wd.check_and_react()
    wd.check_and_react()
    wd.check_and_react()
    pending = directive.read_pending()
    # Three rapid-fire checks → only one directive entry (cooldown active).
    assert len(pending) == 1


def test_register_oom_watchdog_fires_on_scheduler(tmp_path: Path) -> None:
    cap = AdaptiveCap(initial_max_iterations=10)
    directive = DirectiveFile(tmp_path / "directive.md")
    wd = OOMWatchdog(
        cap=cap,
        directive=directive,
        threshold_pct=0.50,
        probe=lambda: (9_000, 10_000),
    )
    sched = HeartbeatScheduler()
    register_oom_watchdog(scheduler=sched, watchdog=wd, cadence_s=10.0)

    fired = sched.fire_due(now=20.0)
    assert "polaris.oom_watchdog" in fired
    assert cap.current_max_iterations() == 5  # shrunk
