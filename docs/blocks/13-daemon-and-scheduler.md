---
title: "Block 13: Daemon and scheduler"
description: The long-running loop that picks the next viable task from a program backlog and escalates on bright-line gates.
---

# 13 · Daemon and scheduler

## What it is

A long-running process (`polaris daemon start`) that:

1. Reads the program backlog (`backlog.jsonl`).
2. Picks the next viable task using a configurable policy
   (FIFO, dependency-aware, reviewer-tier-aware).
3. Dispatches the task to [01 (the loop)](01-agent-loop.md) under the
   program's permission posture.
4. On bright-line escalation, pauses the task, writes a structured ask to
   `STATUS.md`, and notifies per the user's notification policy.
5. On task completion, updates the backlog, the Program Graph, and the
   ReasoningBank.
6. Repeats forever (or until `polaris daemon stop`).

## Why it exists

Because "Polaris runs and grows over time, autonomously" needs a scheduler.
Per-command + overnight loops (ARIS) is not enough — a research program
runs continuously over months.

## Invariants enforced

- Bright-line escalations always pause the task; the daemon never
  silently retries past a bright-line gate.
- Backlog entries are append-only; reordering is a new entry that
  supersedes the prior one.
- Daemon-mode posture defaults to `ask_before_edits` unless the program
  policy explicitly elevates.

## Relation to other blocks

- Drives: [01 (loop)](01-agent-loop.md).
- Reads/writes: [03 (program graph)](03-program-graph.md).
- Coordinates with: [14 (bright-line gates)](14-bright-line-gates.md),
  [12 (research ops)](12-research-ops-layer.md).

## Phase status

- **Phase 7**: ships the daemon, the scheduler policy framework, and
  notification adapters.
