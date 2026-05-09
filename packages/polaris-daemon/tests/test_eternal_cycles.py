"""P22.4 — CONSOLIDATE_DEEP cycle wiring."""
from __future__ import annotations

import json
from pathlib import Path

from harness_eternal import HeartbeatScheduler

from polaris_daemon.eternal_cycles import (
    DeepConsolidateResult,
    default_consolidate_deep_callback,
    load_callback,
    register_consolidate_deep,
)


def test_default_callback_returns_noop_result(tmp_path: Path) -> None:
    result = default_consolidate_deep_callback(tmp_path)
    assert result.detail == "default-noop callback"
    assert result.distilled_traces == 0
    assert result.fused_entities == 0
    assert result.forgotten_claims == 0


def test_register_consolidate_deep_writes_log_when_fired(tmp_path: Path) -> None:
    sched = HeartbeatScheduler()
    program_dir = tmp_path / "prog"
    program_dir.mkdir()

    def my_cb(d: Path) -> DeepConsolidateResult:
        return DeepConsolidateResult(
            fired_at=1.0,
            distilled_traces=3,
            fused_entities=5,
            forgotten_claims=7,
            detail="ran",
        )

    register_consolidate_deep(
        scheduler=sched,
        program_dir=program_dir,
        callback=my_cb,
        cadence_s=10.0,
    )
    # Force-fire by advancing the scheduler past the cadence.
    fired = sched.fire_due(now=20.0)
    assert "polaris.consolidate_deep" in fired

    log = program_dir / ".polaris" / "eternal" / "consolidate-deep.jsonl"
    assert log.exists()
    record = json.loads(log.read_text().splitlines()[-1])
    assert record["distilled_traces"] == 3
    assert record["fused_entities"] == 5
    assert record["forgotten_claims"] == 7
    assert record["detail"] == "ran"


def test_register_consolidate_deep_does_not_fire_before_cadence(tmp_path: Path) -> None:
    sched = HeartbeatScheduler()
    register_consolidate_deep(
        scheduler=sched,
        program_dir=tmp_path,
        callback=default_consolidate_deep_callback,
        cadence_s=86_400.0,  # 24h
    )
    fired = sched.fire_due(now=60.0)  # one minute in
    assert fired == []


def test_load_callback_default_is_noop() -> None:
    cb = load_callback(None)
    assert cb is default_consolidate_deep_callback


def test_load_callback_resolves_module_attr(tmp_path: Path) -> None:
    cb = load_callback("polaris_daemon.eternal_cycles:default_consolidate_deep_callback")
    assert callable(cb)
    result = cb(tmp_path)
    assert isinstance(result, DeepConsolidateResult)
