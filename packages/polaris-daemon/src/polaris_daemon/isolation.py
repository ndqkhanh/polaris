"""P22.6 — adapter that runs a workflow inside ``isolated_runner``.

Use as a drop-in replacement for the workflow callable in
:func:`adapt_workflow`. The wrapper spawns ``python -m
polaris_daemon.isolated_runner``, pipes the call spec to stdin, reads the
status from stdout, and propagates errors as exceptions.

When to enable
--------------
Per the plan §4.3 P22.6, isolation defaults *on* for tasks with
``expected_duration_s > 600`` (long-running tasks suffer most from
context drift), *off* otherwise. The decision is made in
:func:`maybe_isolate` based on a workflow-level annotation
(``workflow.__eternal_isolation__``) or an explicit
``expected_duration_s`` argument.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable


WorkflowFn = Callable[[Path, dict], str]


class IsolatedWorkflowError(RuntimeError):
    """The isolated subprocess exited with an error."""


def isolate_workflow(
    *,
    name: str,
    module_path: str,
    timeout_s: int = 1800,
    extra_pythonpath: list[str] | None = None,
) -> WorkflowFn:
    """Return a callable that runs the workflow in a fresh subprocess.

    ``module_path`` is ``"importable.module:attribute"`` — the same form
    accepted by ``--workflows`` in the CLI. The child imports it lazily;
    no module state crosses the process boundary.

    ``extra_pythonpath`` is prepended to the child's ``PYTHONPATH``.
    Useful for tests whose workflow modules live outside the installed
    package; production callers usually leave it ``None`` and rely on
    the inherited environment.
    """

    def _runner(program_dir: Path, arguments: dict) -> str:
        spec = {
            "workflow": name,
            "module": module_path,
            "program_dir": str(program_dir),
            "arguments": dict(arguments),
        }
        env = os.environ.copy()
        if extra_pythonpath:
            existing = env.get("PYTHONPATH", "")
            joined = os.pathsep.join(list(extra_pythonpath) + ([existing] if existing else []))
            env["PYTHONPATH"] = joined
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "polaris_daemon.isolated_runner"],
                input=json.dumps(spec),
                capture_output=True,
                text=True,
                timeout=timeout_s,
                env=env,
            )
        except subprocess.TimeoutExpired as exc:
            raise IsolatedWorkflowError(
                f"isolated workflow {name!r} exceeded {timeout_s}s"
            ) from exc

        out = (proc.stdout or "").strip()
        if not out:
            raise IsolatedWorkflowError(
                f"isolated workflow {name!r} produced no output "
                f"(rc={proc.returncode}, stderr={proc.stderr!r})"
            )
        try:
            payload = json.loads(out.splitlines()[-1])
        except json.JSONDecodeError as exc:
            raise IsolatedWorkflowError(
                f"isolated workflow {name!r} returned non-JSON: {out!r}"
            ) from exc
        if "error" in payload:
            raise IsolatedWorkflowError(
                f"isolated workflow {name!r} failed: {payload['error']}"
            )
        if proc.returncode != 0:
            raise IsolatedWorkflowError(
                f"isolated workflow {name!r} rc={proc.returncode}: {payload}"
            )
        return str(payload.get("status", ""))

    return _runner


def maybe_isolate(
    name: str,
    fn: WorkflowFn,
    *,
    module_path: str | None,
    expected_duration_s: int | None = None,
    isolate_threshold_s: int = 600,
    timeout_s: int = 1800,
    extra_pythonpath: list[str] | None = None,
) -> WorkflowFn:
    """Apply isolation based on workflow annotation + duration heuristic.

    Returns ``fn`` unchanged if isolation is not warranted. Otherwise
    returns a subprocess-runner.

    A workflow opts in explicitly with::

        @workflow_isolation(yes=True)   # sugar for fn.__eternal_isolation__ = True
        def my_workflow(program_dir, args): ...

    A workflow declares its expected duration with::

        fn.__eternal_expected_duration_s__ = 1200

    The default policy is the plan's recommendation: isolate when
    ``expected_duration_s > 600``.
    """
    explicit = getattr(fn, "__eternal_isolation__", None)
    if explicit is True and module_path is not None:
        return isolate_workflow(
            name=name, module_path=module_path, timeout_s=timeout_s,
            extra_pythonpath=extra_pythonpath,
        )
    if explicit is False:
        return fn

    if expected_duration_s is None:
        expected_duration_s = getattr(fn, "__eternal_expected_duration_s__", 0)
    if expected_duration_s and expected_duration_s > isolate_threshold_s and module_path:
        return isolate_workflow(
            name=name, module_path=module_path, timeout_s=timeout_s,
            extra_pythonpath=extra_pythonpath,
        )
    return fn
