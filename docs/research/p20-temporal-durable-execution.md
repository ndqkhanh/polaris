---
title: "Phase 20 — Temporal as durable execution substrate"
description: For multi-week / multi-month research programmes, run the daemon's outer scheduling loop on Temporal so worker crashes, deploys, and rate-limit retries don't lose progress.
---

# Phase 20 — Temporal as durable execution substrate

Polaris's research programmes can run for weeks or months. Process
crashes, machine reboots, deploys, rate-limit-induced retries, and
unexpected shutdowns are inevitable on those timescales. Temporal
([150](../../../docs/150-temporal-durable-execution-substrate.md))
provides the canonical *durable execution* substrate: workflow code
is replay-safe, activities are retried automatically with
configurable policies, multi-day waits cost zero compute while
suspended, and inspection / intervention via signals + queries is
built in.

P20 makes Temporal the optional outer substrate for long-running
programmes. The existing daemon (P7) continues to work for short
programmes and CLI-driven runs; Temporal is opt-in when programme
duration warrants it.

## Scope

- **Temporal client + worker** (new `polaris_daemon.durable`):
    - `temporal_client.py` — connection to a Temporal cluster (self-
      hosted or Temporal Cloud).
    - Worker registration: Polaris's daemon process becomes a
      Temporal worker for `polaris-research-program` task queue.
- **Workflow + activity decomposition** (new
  `polaris_daemon.durable.workflows`):
    - **Workflow code** (deterministic, replay-safe, no side
      effects):
      ```python
      @workflow.defn
      class ResearchProgram:
          @workflow.run
          async def run(self, brief: ProgramBrief) -> ProgramResult:
              while not self._terminated:
                  plan = await workflow.execute_activity(
                      think_activity,
                      brief, self.memory,
                      start_to_close_timeout=timedelta(minutes=10),
                  )
                  if plan.action == "wait":
                      await workflow.sleep(timedelta(minutes=15))
                      continue
                  result = await workflow.execute_activity(
                      execute_activity,
                      plan,
                      start_to_close_timeout=timedelta(hours=24),
                      heartbeat_timeout=timedelta(minutes=5),
                  )
                  self.memory = await workflow.execute_activity(
                      reflect_activity,
                      brief, self.memory, result,
                      start_to_close_timeout=timedelta(minutes=10),
                  )
              return self.assemble_result()
      ```
    - **Activity code** (non-deterministic, side-effecting,
      retried):
        - `think_activity` — invokes the planner LLM.
        - `execute_activity` — dispatches to the appropriate skill
          (Crew or Flow); manages experiment launch + zero-cost
          monitoring.
        - `reflect_activity` — invokes the reflection LLM; updates
          memory; updates Provenance Ledger.
- **Signals + queries** (new
  `polaris_daemon.durable.signals`):
    - `signal_human_directive(workflow_id, directive)` — write to
      `HUMAN_DIRECTIVE.md` and signal the workflow to consume on
      next cycle.
    - `signal_pause(workflow_id)` — graceful pause; workflow
      remains suspended until `signal_resume` arrives.
    - `signal_cancel(workflow_id)` — graceful cancellation with
      cleanup activity.
    - `query_status(workflow_id)` → current phase, last metric,
      next planned action.
    - `query_cost_ledger(workflow_id, since)` → P13 cost-ledger
      slice.
- **CLI integration** (new
  `polaris_cli.durable_cmds`):
    - `polaris program list` — list running Temporal workflows.
    - `polaris program signal <id> --human-directive "<text>"` —
      send a directive to a running programme.
    - `polaris program describe <id>` — replay event history.
    - `polaris program cancel <id>` — graceful cancellation.
- **Zero-cost monitoring inside activities** (P13 + P20
  integration):
    - Long-running activities (`execute_activity` for an experiment)
      use zero-cost monitoring internally, with periodic Temporal
      heartbeats so the cluster knows the activity is still alive.
    - Heartbeat interval: 5 min (well under
      `heartbeat_timeout`).
    - The activity *returns* when the OS-level state-transition
      event fires; Temporal then advances the workflow.
- **Versioning for in-flight programmes** (new
  `polaris_daemon.durable.versioning`):
    - Workflow code uses `workflow.getVersion(...)` to handle code
      changes between deploys.
    - In-flight programmes whose workflow code semantics changed
      flag for HITL review under
      `BL-PROGRAM-RESUME-AFTER-DEPLOY`.

## Out of scope

- **Forcing all programmes to use Temporal**. Short programmes and
  CLI-driven runs continue to use the existing daemon; Temporal
  is opt-in.
- **Operating a Temporal cluster ourselves**. Polaris ships as a
  Temporal *worker*; running the cluster is the user's
  operational concern (or paid Temporal Cloud).
- **Distributed-worker scheduling across many machines**. Single-
  worker is the v2 target. Multi-worker scaling is a v2.x concern
  for users running many concurrent programmes.

## New bright lines

- **`BL-PROGRAM-RESUME-AFTER-DEPLOY`** — resuming a programme after
  a runtime upgrade whose semantics changed (workflow code is
  versioned via `workflow.getVersion()`) requires explicit HITL
  confirmation. Unattended resume could subtly change programme
  behaviour.
- **`BL-LONG-RUNNING-PROGRAM-START`** — starting a programme
  expected to run > 30 days requires HITL acknowledgement of the
  resource and time commitment. Sister to existing `BL-DAEMON-START`
  but tightens the timescale.

## Acceptance criteria

- **Crash-safe resume**: simulated worker crash mid-programme
  (kill -9 the worker process, then restart it) — programme resumes
  from event history with no progress loss. Validated on a
  3-cycle sample programme.
- **Long-suspension cost**: a programme that suspends for 24h
  (e.g., waiting on an external review) consumes zero LLM tokens
  during the suspension; Temporal cluster cost tracked separately.
- **30-day deployment**: a real or simulated programme runs ≥ 30
  days without manual intervention, completing ≥ 95% of planned
  cycles. Cost ledger consistent with P13 expectations.
- **Signals work end-to-end**: `signal_human_directive` from CLI
  consumed within one cycle on a live programme; programme reflects
  the directive in next plan.
- **Determinism violations fail fast**: a deliberate violation
  (using `time.time()` directly in workflow code) raises a Temporal
  determinism error in tests, before deployment.

## Migration from existing P0–P7

The existing `polaris-daemon` continues to work for short / medium
programmes. P20 adds the *option* of running long programmes on
Temporal — the daemon continues to coordinate when not on Temporal,
and orchestrates Temporal-backed programmes when they are.

The split:
- **Existing daemon**: short programmes (< 1 week), interactive CLI
  runs, single-shot tasks.
- **Temporal-backed**: long programmes (> 1 week), expected
  multi-restart workloads, programmes that need crash-safe
  reproducibility.

A programme can be migrated from daemon-mode to Temporal-mode at any
point by running `polaris program migrate-to-temporal <slug>`. The
migration packages the current programme state into a workflow
input and starts a new Temporal workflow from that state.

## Source artefacts

- [`/docs/150-temporal-durable-execution-substrate.md`](../../../docs/150-temporal-durable-execution-substrate.md)
- Temporal docs: https://docs.temporal.io/.
- Temporal Python SDK:
  https://github.com/temporalio/sdk-python.
- Adjacent operational chapters:
  [`/docs/124-agent-level-production-patterns.md`](../../../docs/124-agent-level-production-patterns.md),
  [`/docs/125-system-level-production-patterns.md`](../../../docs/125-system-level-production-patterns.md),
  [`/docs/123-robustness-fault-tolerance.md`](../../../docs/123-robustness-fault-tolerance.md).

## Estimated effort

~3–4 weeks. Workflow + activity decomposition is ~1.5 weeks
(including the determinism discipline learning curve). Signals +
queries are ~3 days. CLI integration is ~3 days. Zero-cost
monitoring within activities is ~3 days (it's mostly a refactor of
P13 work). Versioning logic + tests is ~3 days. End-to-end crash-
safety testing on a real long-running programme is ~1 week.

This is the *highest-effort-to-value-ratio* phase for users who
genuinely run multi-month programmes; for short workloads the
existing daemon remains the right tool.
