---
title: "Block 05: ReasoningBank"
description: Distilled lessons from past trajectories — strategies that worked, anti-patterns that didn't.
---

# 05 · ReasoningBank

## What it is

A typed store of `Trajectory` and `Lesson` records inspired by *ReasoningBank*
(Google, 2025). Failure-distillation is first-class: a failed trajectory
becomes an anti-skill (a description of the misstep + the recovery move).

## Why it exists

So Polaris gets smarter the more it works. So future skill invocations get
the relevant lessons (positive AND negative) injected as context prefix
(MaTTS-style).

## Invariants enforced

- Lessons are immutable once written; updates ship as new lessons.
- Polarity (`SUCCESS` vs `FAILURE`) is preserved on retrieval — anti-skills
  are never silently downgraded.
- Lessons reference their source trajectories; provenance is traceable.

## Relation to other blocks

- Reads source events from: [16 (HIR)](16-observability-hir.md).
- Read by: [01 (loop)](01-agent-loop.md) on context build.
- Feeds: [10 (skill auto-creator)](10-skill-auto-creator.md) — new skills
  are proposed from clusters of related lessons.

## Phase status

- **Phase 1b**: ships the schema, the JSONL store, and the basic
  recall-by-task-signature retrieval.
- **Phase 7**: adds MaTTS-style scaling and the auto-creator pipeline.
