"""Adapt synchronous Polaris workflows to run under Eternal Mode.

P22.1–P22.3 — wraps each workflow callable in a Restate workflow so:

* **P22.1 (durability)** — every invocation is journaled. A crash mid-task
  leaves a row in the SQLite journal; the next daemon tick replays it
  without re-running steps that already completed. (At present each
  workflow body is a *single* journaled step. Per-step boundaries inside
  ``polaris_skills.workflows.*`` is a follow-up that lands as those
  workflows migrate one at a time.)
* **P22.2 (per-task watchdog)** — :func:`asyncio.wait_for` enforces a hard
  deadline. A hung workflow raises :class:`TimeoutError`; the daemon's
  retry path takes over.
* **P22.3 (workflow-level breaker)** — failures within a sliding window
  quarantine the workflow class. Quarantined workflows return a
  ``quarantined:<name>`` status without dispatching; an operator writes
  ``{"kind": "unblock", "payload": {"workflow": "<name>"}}`` to the
  directive file to clear the quarantine.

The adapter preserves the existing ``Callable[[Path, dict], str]`` shape
that ``Daemon._run_task`` expects, so this is a drop-in upgrade — no
changes to the daemon body itself.
"""
from __future__ import annotations

import asyncio
import uuid
from pathlib import Path
from typing import Callable

from harness_eternal import CircuitBreaker
from harness_eternal.restate import LocalRuntime, RestateRuntime, step, workflow


WorkflowFn = Callable[[Path, dict], str]


def _workflow_name(name: str) -> str:
    return f"polaris.workflow.{name}"


def adapt_workflow(
    name: str,
    fn: WorkflowFn,
    *,
    runtime: LocalRuntime | RestateRuntime,
    breaker: CircuitBreaker,
    deadline_s: int,
) -> WorkflowFn:
    """Return a sync wrapper that the Polaris :class:`Daemon` invokes.

    Inside the wrapper:

    1. Quarantine check — if the breaker has tripped, return
       ``"quarantined:<name>"`` without running anything.
    2. Restate invocation under :func:`asyncio.wait_for` for the deadline.
    3. On success: ``breaker.record_success(name)`` + return status.
    4. On timeout: ``breaker.record_failure(name)`` + raise :class:`TimeoutError`.
    5. On other exceptions: ``breaker.record_failure(name)`` + re-raise.
    """
    wf_name = _workflow_name(name)

    @workflow(name=wf_name)
    async def adapted(ctx, program_dir_str: str, arguments: dict) -> str:  # noqa: ANN001
        return await step(
            ctx,
            lambda: asyncio.to_thread(fn, Path(program_dir_str), arguments),
            step_name=name,
        )

    runtime.register(adapted, name=wf_name)

    def sync_wrapper(program_dir: Path, arguments: dict) -> str:
        if breaker.is_quarantined(wf_name):
            return f"quarantined:{wf_name}"
        # New invocation_id per call — concurrent invocations don't collide
        # in the journal even though they share a workflow name.
        invocation_id = f"{wf_name}:{uuid.uuid4().hex[:16]}"
        try:
            return asyncio.run(
                asyncio.wait_for(
                    runtime.invoke(
                        wf_name,
                        str(program_dir),
                        dict(arguments),
                        invocation_id=invocation_id,
                    ),
                    timeout=deadline_s if deadline_s > 0 else None,
                )
            )
        except asyncio.TimeoutError as exc:
            breaker.record_failure(wf_name)
            raise TimeoutError(
                f"workflow {name!r} exceeded {deadline_s}s deadline"
            ) from exc
        except Exception:
            breaker.record_failure(wf_name)
            raise
        else:
            breaker.record_success(wf_name)

    return sync_wrapper


def adapt_registry(
    workflows: dict[str, WorkflowFn],
    *,
    runtime: LocalRuntime | RestateRuntime,
    breaker: CircuitBreaker,
    deadline_s: int,
) -> dict[str, WorkflowFn]:
    """Adapt every workflow in the registry. Same surface — drop-in for
    :class:`Daemon`'s ``workflows=`` parameter."""
    return {
        name: adapt_workflow(
            name, fn, runtime=runtime, breaker=breaker, deadline_s=deadline_s
        )
        for name, fn in workflows.items()
    }
