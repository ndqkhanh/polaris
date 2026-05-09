"""P22.1 / P22.2 / P22.3 adapter behaviour."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from harness_eternal import CircuitBreaker
from harness_eternal.restate import LocalRuntime
from polaris_daemon.eternal_adapter import adapt_workflow, adapt_registry


def test_adapter_preserves_workflow_callable_shape(tmp_path: Path) -> None:
    runtime = LocalRuntime(tmp_path / "rt")
    breaker = CircuitBreaker(after=10)

    def echo(program_dir: Path, args: dict) -> str:
        return f"echo:{args.get('msg', '')}"

    wrapped = adapt_workflow(
        "echo", echo, runtime=runtime, breaker=breaker, deadline_s=5
    )
    out = wrapped(tmp_path, {"msg": "hi"})
    assert out == "echo:hi"


def test_adapter_journals_each_invocation(tmp_path: Path) -> None:
    runtime = LocalRuntime(tmp_path / "rt")
    breaker = CircuitBreaker(after=10)
    calls = {"n": 0}

    def fn(program_dir: Path, args: dict) -> str:
        calls["n"] += 1
        return "ok"

    wrapped = adapt_workflow(
        "tally", fn, runtime=runtime, breaker=breaker, deadline_s=5
    )
    wrapped(tmp_path, {})
    wrapped(tmp_path, {})

    import sqlite3
    db = tmp_path / "rt" / "journal.sqlite3"
    conn = sqlite3.connect(db.as_posix())
    inv_count = conn.execute("SELECT COUNT(*) FROM invocations").fetchone()[0]
    conn.close()
    # Each call gets a fresh invocation_id, so the journal records 2 rows.
    assert inv_count == 2
    assert calls["n"] == 2


def test_adapter_enforces_deadline(tmp_path: Path) -> None:
    runtime = LocalRuntime(tmp_path / "rt")
    breaker = CircuitBreaker(after=10)

    def slow(program_dir: Path, args: dict) -> str:
        time.sleep(2.0)
        return "done"

    wrapped = adapt_workflow(
        "slow", slow, runtime=runtime, breaker=breaker, deadline_s=1
    )
    with pytest.raises(TimeoutError) as exc:
        wrapped(tmp_path, {})
    assert "exceeded 1s deadline" in str(exc.value)


def test_adapter_records_breaker_failure_on_timeout(tmp_path: Path) -> None:
    runtime = LocalRuntime(tmp_path / "rt")
    breaker = CircuitBreaker(after=2)

    def slow(program_dir: Path, args: dict) -> str:
        time.sleep(2.0)
        return "done"

    wrapped = adapt_workflow(
        "slow", slow, runtime=runtime, breaker=breaker, deadline_s=1
    )
    for _ in range(2):
        with pytest.raises(TimeoutError):
            wrapped(tmp_path, {})
    assert breaker.is_quarantined("polaris.workflow.slow")


def test_adapter_records_breaker_failure_on_exception(tmp_path: Path) -> None:
    runtime = LocalRuntime(tmp_path / "rt")
    breaker = CircuitBreaker(after=3)

    def boom(program_dir: Path, args: dict) -> str:
        raise RuntimeError("nope")

    wrapped = adapt_workflow(
        "boom", boom, runtime=runtime, breaker=breaker, deadline_s=5
    )
    for _ in range(3):
        with pytest.raises(RuntimeError):
            wrapped(tmp_path, {})
    assert breaker.is_quarantined("polaris.workflow.boom")


def test_adapter_returns_quarantined_status_when_tripped(tmp_path: Path) -> None:
    runtime = LocalRuntime(tmp_path / "rt")
    breaker = CircuitBreaker(after=1)

    def always_ok(program_dir: Path, args: dict) -> str:
        return "ok"

    wrapped = adapt_workflow(
        "ok", always_ok, runtime=runtime, breaker=breaker, deadline_s=5
    )

    # Manually trip the breaker.
    breaker.record_failure("polaris.workflow.ok")
    out = wrapped(tmp_path, {})
    assert out == "quarantined:polaris.workflow.ok"


def test_adapter_unblock_clears_quarantine(tmp_path: Path) -> None:
    runtime = LocalRuntime(tmp_path / "rt")
    breaker = CircuitBreaker(after=1)

    def fn(program_dir: Path, args: dict) -> str:
        return "ok"

    wrapped = adapt_workflow(
        "fn", fn, runtime=runtime, breaker=breaker, deadline_s=5
    )
    breaker.record_failure("polaris.workflow.fn")
    assert wrapped(tmp_path, {}) == "quarantined:polaris.workflow.fn"

    breaker.unblock("polaris.workflow.fn")
    assert wrapped(tmp_path, {}) == "ok"


def test_adapt_registry_wraps_every_workflow(tmp_path: Path) -> None:
    runtime = LocalRuntime(tmp_path / "rt")
    breaker = CircuitBreaker(after=10)

    registry = {
        "a": lambda p, a: "a-result",
        "b": lambda p, a: "b-result",
        "c": lambda p, a: "c-result",
    }
    adapted = adapt_registry(
        registry, runtime=runtime, breaker=breaker, deadline_s=5
    )
    assert set(adapted.keys()) == {"a", "b", "c"}
    assert adapted["a"](tmp_path, {}) == "a-result"
    assert adapted["b"](tmp_path, {}) == "b-result"
    assert adapted["c"](tmp_path, {}) == "c-result"
