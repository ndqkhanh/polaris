"""``polaris-daemon`` command-line entry point.

Wires :class:`Daemon` into :class:`harness_eternal.EternalLoop` so the daemon
runs forever under a supervisor (systemd / launchd) with a real watchdog,
budget envelope, directive-file HITL, and Restate-backed durability.

This is the wrapper the docstring at ``daemon.py:3`` has always promised
("real production deployment wraps this in
``while not stopped: daemon.tick(); sleep(interval)``") — finally honoured.

Usage
-----
::

    python -m polaris_daemon run <program-dir> \
        --workflows polaris_skills.workflows:registry \
        --usd-per-day 2.0

    python -m polaris_daemon emit-units <program-dir> \
        --output-dir ./scripts

The ``run`` subcommand blocks; the ``emit-units`` subcommand writes a
``polaris-daemon.service`` (systemd) and ``com.polaris.daemon.plist``
(launchd) into ``--output-dir`` and exits.
"""
from __future__ import annotations

import argparse
import asyncio
import importlib
import sys
from pathlib import Path
from typing import Any, Callable

from harness_eternal import Budget, CircuitBreaker, EternalLoop, MemoryCap
from harness_eternal.restate import LocalRuntime, step, workflow
from harness_eternal.supervisor import generate_units
from polaris_core.permissions import ActionKind, PermissionBridge, PermissionMode

from .daemon import Daemon, IdlePolicy
from .eternal_adapter import adapt_registry
from .eternal_cycles import load_callback, register_consolidate_deep
from .oom_watchdog import AdaptiveCap, OOMWatchdog, register_oom_watchdog
from .queue import TaskQueue


WorkflowFn = Callable[[Path, dict[str, Any]], str]


# ---------------------------------------------------------------------------
# Workflow loading
# ---------------------------------------------------------------------------


def _load_workflow_registry(spec: str | None) -> dict[str, WorkflowFn]:
    """Resolve ``module:attribute`` to a workflow dict.

    A bare ``--workflows`` is allowed and yields an empty registry — the
    daemon then runs in idle-only mode, which is useful for soak-prep
    smoke tests.
    """
    if spec is None or not spec.strip():
        return {}
    if ":" not in spec:
        raise ValueError(
            f"--workflows expects 'module:attribute' (got {spec!r})"
        )
    module_name, attr = spec.split(":", 1)
    module = importlib.import_module(module_name)
    registry = getattr(module, attr)
    if not isinstance(registry, dict):
        raise TypeError(
            f"workflow registry {spec!r} is not a dict (got {type(registry)})"
        )
    return registry


# ---------------------------------------------------------------------------
# Tick workflow — the per-iteration body
# ---------------------------------------------------------------------------


def _build_tick_workflow(daemon: Daemon):
    """Wrap ``daemon.tick()`` (sync) as a Restate workflow.

    P22.0 — the tick is a single journaled step. P22.1 replaces this
    with per-task workflows that have explicit step boundaries inside
    ``polaris_skills.workflows.*``.

    The daemon's tick is *not* idempotent in the strict sense (state
    advances each call) but is safe to *replay* — replay returns the
    recorded status without touching the daemon, which is what we want
    after a crash. New invocations always get a fresh ``invocation_id``
    so step records do not collide.
    """

    @workflow(name="polaris.tick")
    async def polaris_tick(ctx) -> str:  # noqa: ANN001
        # ``asyncio.to_thread(daemon.tick)`` returns a coroutine that
        # `step()` awaits — the daemon runs in the default executor,
        # the event loop stays responsive.
        return await step(
            ctx,
            lambda: asyncio.to_thread(daemon.tick),
            step_name="daemon_tick",
        )

    return polaris_tick


# ---------------------------------------------------------------------------
# Subcommand: run
# ---------------------------------------------------------------------------


def _cmd_run(args: argparse.Namespace) -> int:
    program_dir = Path(args.program_dir).expanduser().resolve()
    if not program_dir.exists():
        sys.stderr.write(f"program dir does not exist: {program_dir}\n")
        return 2

    workflows = _load_workflow_registry(args.workflows)

    # Single shared runtime for both the adapter and the EternalLoop —
    # avoids two SQLite connections fighting over the same journal file.
    eternal_dir = program_dir / ".polaris" / "eternal"
    runtime = LocalRuntime(eternal_dir / "restate")
    breaker = CircuitBreaker(after=args.breaker_after)

    # P22.1–P22.3 — adapt each workflow for durability + deadline + breaker.
    workflows = adapt_registry(
        workflows,
        runtime=runtime,
        breaker=breaker,
        deadline_s=args.deadline_per_task_s,
    )

    queue = TaskQueue(program_dir)

    # Permission bridge — production runs through the bright-line gate. Tests
    # and CI pass --pre-approve daemon_start to bypass the HITL prompt.
    pre_approved = set()
    for name in args.pre_approve or []:
        try:
            pre_approved.add(ActionKind[name.upper()])
        except KeyError:
            sys.stderr.write(f"unknown action kind: {name}\n")
            return 2
    bridge = PermissionBridge(
        mode=PermissionMode(args.permission_mode),
        pre_approved_kinds=frozenset(pre_approved),
    )

    daemon = Daemon(
        program_dir=program_dir,
        queue=queue,
        workflows=workflows,
        idle_policy=IdlePolicy(args.idle_policy),
        max_attempts=args.max_attempts,
        bridge=bridge,
    )
    daemon.start()  # honours BL-DAEMON-START gate

    tick_wf = _build_tick_workflow(daemon)
    loop = EternalLoop(
        name="polaris",
        state_dir=eternal_dir,
        workflow=tick_wf,
        runtime=runtime,
        breaker=breaker,
        budget=Budget(
            usd_per_day=args.usd_per_day,
            tokens_per_day=args.tokens_per_day,
            wallclock_per_day_h=24.0,
        ),
        memory_cap=MemoryCap(),
        deadline_per_iter_s=args.deadline_per_iter_s,
        poll_interval_s=args.poll_interval_s,
        breaker_after=args.breaker_after,
        health_port=args.health_port,
        enable_health_endpoint=not args.no_health_endpoint,
    )
    # P22.4 — register the nightly CONSOLIDATE_DEEP cycle.
    deep_cb = load_callback(args.consolidate_deep_callback)
    register_consolidate_deep(
        scheduler=loop.heartbeat,
        program_dir=program_dir,
        callback=deep_cb,
        cadence_s=args.consolidate_deep_every_s,
    )

    # P22.5 — register the OOM watchdog. The cap is an in-process shared
    # object; workflows that want to honour it can read
    # ``loop.adaptive_cap.current_max_iterations()`` (we attach it to the
    # loop for convenient downstream access).
    cap = AdaptiveCap(initial_max_iterations=args.initial_max_iterations)
    watchdog = OOMWatchdog(
        cap=cap,
        directive=loop.directive,
        threshold_pct=args.oom_threshold_pct,
    )
    register_oom_watchdog(
        scheduler=loop.heartbeat,
        watchdog=watchdog,
        cadence_s=args.oom_check_every_s,
    )
    loop.adaptive_cap = cap  # type: ignore[attr-defined]

    iters = loop.run_forever(
        max_iterations=args.max_iterations if args.max_iterations > 0 else None
    )
    sys.stdout.write(f"polaris-daemon: ran {iters} iteration(s)\n")
    return 0


# ---------------------------------------------------------------------------
# Subcommand: emit-units
# ---------------------------------------------------------------------------


def _cmd_emit_units(args: argparse.Namespace) -> int:
    program_dir = Path(args.program_dir).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    exec_start = (
        f"{sys.executable} -m polaris_daemon run {program_dir.as_posix()} "
        f"--workflows {args.workflows or ''} "
        f"--usd-per-day {args.usd_per_day}"
    )
    sysd, plist = generate_units(
        name="polaris",
        exec_start=exec_start,
        working_directory=program_dir,
        description="Polaris autonomous research daemon (Eternal Mode)",
    )
    (output_dir / "polaris-daemon.service").write_text(sysd)
    (output_dir / "com.polaris.daemon.plist").write_text(plist)
    sys.stdout.write(
        f"polaris-daemon: wrote unit files to {output_dir}\n"
    )
    return 0


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="polaris-daemon",
        description="Polaris autonomous daemon (Eternal Mode)",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="run the daemon under Eternal Mode")
    run.add_argument("program_dir", help="program directory (e.g., ~/research/foo)")
    run.add_argument(
        "--workflows",
        default=None,
        help="workflow registry, 'module:attr' (default: empty)",
    )
    run.add_argument("--idle-policy", default="sleep", choices=[p.value for p in IdlePolicy])
    run.add_argument("--max-attempts", type=int, default=3)
    run.add_argument(
        "--deadline-per-task-s",
        type=int,
        default=1800,
        help="hard deadline per workflow invocation (P22.2). 0 disables.",
    )
    # P22.4 — sleep-time compute
    run.add_argument(
        "--consolidate-deep-callback",
        default=None,
        help="callback for the nightly CONSOLIDATE_DEEP cycle, 'mod:attr' (P22.4)",
    )
    run.add_argument(
        "--consolidate-deep-every-s",
        type=float,
        default=86_400.0,
        help="cadence of CONSOLIDATE_DEEP cycle (default: 24h)",
    )
    # P22.5 — OOM-adaptive iteration cap
    run.add_argument(
        "--initial-max-iterations",
        type=int,
        default=10,
        help="starting max_iterations cap workflows respect (P22.5)",
    )
    run.add_argument(
        "--oom-threshold-pct",
        type=float,
        default=0.80,
        help="shrink the cap when RSS / limit exceeds this fraction (P22.5)",
    )
    run.add_argument(
        "--oom-check-every-s",
        type=float,
        default=60.0,
        help="cadence of the OOM watchdog cycle (default: 60s)",
    )
    run.add_argument(
        "--permission-mode",
        default="normal",
        choices=[m.value for m in PermissionMode],
    )
    run.add_argument(
        "--pre-approve",
        action="append",
        default=[],
        metavar="ACTION_KIND",
        help="bypass HITL for this action kind (e.g., daemon_start)",
    )
    run.add_argument("--usd-per-day", type=float, default=2.0)
    run.add_argument("--tokens-per-day", type=int, default=2_000_000)
    run.add_argument("--deadline-per-iter-s", type=int, default=600)
    run.add_argument("--poll-interval-s", type=float, default=1.0)
    run.add_argument("--breaker-after", type=int, default=5)
    run.add_argument("--health-port", type=int, default=9100)
    run.add_argument("--no-health-endpoint", action="store_true")
    run.add_argument(
        "--max-iterations",
        type=int,
        default=0,
        help="exit after N iterations (0 = run forever; for tests)",
    )
    run.set_defaults(func=_cmd_run)

    emit = sub.add_parser("emit-units", help="write systemd + launchd unit files")
    emit.add_argument("program_dir")
    emit.add_argument("--output-dir", default="./scripts")
    emit.add_argument("--workflows", default=None)
    emit.add_argument("--usd-per-day", type=float, default=2.0)
    emit.set_defaults(func=_cmd_emit_units)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
