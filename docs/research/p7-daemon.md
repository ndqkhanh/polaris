---
title: "Phase 7 — Daemon, self-evolution, ResearchOps"
description: Polaris as a long-running, self-improving research collaborator.
---

# Phase 7 — Daemon, self-evolution, ResearchOps

P1-P6 ship Polaris as a session-scoped CLI that does one thing per
invocation. P7 makes Polaris a long-running collaborator that wakes up,
picks tasks from the program backlog, makes progress, and reports back
— without losing the invariants from the earlier phases.

This is the most interesting and the most dangerous phase. Bright
lines are the load-bearing wall.

## Three concerns

### 1. Daemon mode (`polaris-daemon`, block 13)

- A long-running process per program directory.
- Reads the Task backlog (graph nodes of kind `Task`) and dispatches
  one task per turn against the appropriate skill.
- Stops on:
    - empty backlog,
    - bright-line escalation (queues a HITL request),
    - any reviewer veto + retry-budget exhausted,
    - operator-supplied wall-clock or budget cap.
- Sleep/wake schedule is operator-configurable (cron-like). When
  asleep, the daemon flushes ledgers + cost ledger and stops emitting
  HIR events to its session file (writes a `daemon_idle` marker).

### 2. Self-evolution (the skill auto-creator, block 10)

- Observes successful tool dispatch sequences from the HIR event
  stream.
- Proposes a new SKILL.md when it detects a recurring pattern that
  isn't covered by an existing skill.
- The proposed skill goes through three gates before promotion:
    1. **Cross-family review.** Reviewer model audits the proposal
       against the historical evidence.
    2. **Held-out eval.** The proposed skill must outperform the
       baseline (no skill / closest existing skill) on a held-out task
       set generated from past successes.
    3. **Operator approval** (bright-line `BL-PROMOTE-SKILL`).
- Promoted skills land under `~/.polaris/skills/auto/` so a human can
  audit the diff before a `git add`.

### 3. ResearchOps (block 12 full)

- Compute budget tracking + alerting (`alert if monthly cost > N`).
- Sponsor reports (`sponsor-report --week` summarises the program's
  ledger + claims since the last report).
- Collaborator handoff (`handoff --to <human>` packages the program
  graph + wiki + open tasks into a portable artefact).
- Lab notebook export (LaTeX + JSON, for the human's own records).

## New bright lines

- `BL-DAEMON-START` — starting a long-running daemon for a program
  (acknowledges multi-day autonomous work begins).
- `BL-PROMOTE-SKILL` — promoting an auto-created skill to the global
  registry.
- `BL-SPEND-OVER` — about-to-exceed the per-program USD cap. Distinct
  from `BL-LARGE-RUN` because it triggers on accumulated cost rather
  than a single run.

## Invariants daemon mode does NOT relax

- Cross-model adversarial pair (ADR-002): even in daemon mode, we
  refuse same-family review.
- Provenance + ClaimGate (block 06+08): every emitted claim still has
  a row.
- Bright lines (block 14): the daemon queues, never bypasses.

## Acceptance criteria

- The daemon can run a P1+P2 program for 24 hours of wall clock
  against a deterministic toy ML task and produce: (a) a populated
  Task backlog of follow-ups, (b) a sponsor report, (c) zero
  bright-line bypasses.
- The skill auto-creator promotes at least one auto-skill in a
  longitudinal test (multi-program corpus) and the promoted skill
  beats the baseline on the held-out tasks.

## Why P7 is last

The daemon's failure modes — runaway cost, accidental publish,
reviewer collusion — are *exactly* the ones P1-P6 invariants are
designed to prevent. We ship the daemon only after every invariant has
been hardened in user-facing usage; that way the daemon is the
*easiest* place to enforce them, not the first.

## Estimated effort

~6-8 weeks. The daemon scheduler, the skill auto-creator's gating
pipeline, and the ResearchOps reporting are roughly equal-cost
sub-phases. We will likely split P7 into P7a (daemon), P7b
(self-evolution), P7c (ResearchOps) when implementation begins.
