"""P22.6 — Ralph-style task isolation via subprocess."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from polaris_daemon.isolation import (
    IsolatedWorkflowError,
    isolate_workflow,
    maybe_isolate,
)


# Test workflow lives in this file. We pass the tests directory through
# ``extra_pythonpath`` so the subprocess can ``import test_isolation``.
_TESTS_DIR = [str(Path(__file__).resolve().parent)]


def echo_pid_workflow(program_dir: Path, arguments: dict) -> str:
    target = program_dir / "echo.json"
    payload = {
        "pid": os.getpid(),
        "args": arguments,
        "calls_seen": _CALLS,  # always 0 in a fresh subprocess
    }
    target.write_text(json.dumps(payload))
    return f"echo:{arguments.get('msg', '')}"


_CALLS = 0


def test_isolated_workflow_runs_in_subprocess(tmp_path: Path) -> None:
    runner = isolate_workflow(
        name="echo",
        module_path="test_isolation:echo_pid_workflow",
        timeout_s=20,
        extra_pythonpath=_TESTS_DIR,
    )
    parent_pid = os.getpid()
    out = runner(tmp_path, {"msg": "hi"})
    assert out == "echo:hi"

    payload = json.loads((tmp_path / "echo.json").read_text())
    assert payload["pid"] != parent_pid, "workflow ran in the parent process"
    assert payload["args"] == {"msg": "hi"}
    assert payload["calls_seen"] == 0


def test_isolated_workflow_error_surfaces_as_exception(tmp_path: Path) -> None:
    runner = isolate_workflow(
        name="bogus",
        module_path="not_a_module:not_a_function",
        timeout_s=10,
    )
    with pytest.raises(IsolatedWorkflowError) as exc:
        runner(tmp_path, {})
    assert "failed" in str(exc.value).lower()


def test_maybe_isolate_respects_explicit_opt_in(tmp_path: Path) -> None:
    def short_fn(p: Path, a: dict) -> str:
        return "in-process"

    short_fn.__eternal_isolation__ = True  # type: ignore[attr-defined]
    wrapped = maybe_isolate(
        "short", short_fn,
        module_path="test_isolation:echo_pid_workflow",
        extra_pythonpath=_TESTS_DIR,
    )
    out = wrapped(tmp_path, {"msg": "x"})
    assert out == "echo:x"


def test_maybe_isolate_respects_explicit_opt_out(tmp_path: Path) -> None:
    def fn(p: Path, a: dict) -> str:
        return "in-process"

    fn.__eternal_isolation__ = False  # type: ignore[attr-defined]
    fn.__eternal_expected_duration_s__ = 9999  # type: ignore[attr-defined]
    wrapped = maybe_isolate(
        "fn", fn, module_path="test_isolation:echo_pid_workflow"
    )
    # explicit=False wins over duration heuristic.
    assert wrapped is fn


def test_maybe_isolate_uses_duration_heuristic(tmp_path: Path) -> None:
    def long_fn(p: Path, a: dict) -> str:
        return "in-process"

    long_fn.__eternal_expected_duration_s__ = 1200  # 20 min > 600 threshold

    wrapped = maybe_isolate(
        "long", long_fn,
        module_path="test_isolation:echo_pid_workflow",
        extra_pythonpath=_TESTS_DIR,
    )
    assert wrapped is not long_fn
    out = wrapped(tmp_path, {"msg": "y"})
    assert out == "echo:y"


def test_maybe_isolate_short_task_runs_in_process(tmp_path: Path) -> None:
    def short_fn(p: Path, a: dict) -> str:
        return "in-process"

    short_fn.__eternal_expected_duration_s__ = 30  # well under threshold
    wrapped = maybe_isolate(
        "short", short_fn,
        module_path="test_isolation:echo_pid_workflow",
    )
    assert wrapped is short_fn
    assert wrapped(tmp_path, {}) == "in-process"
