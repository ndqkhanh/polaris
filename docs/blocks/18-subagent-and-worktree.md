---
title: "Block 18: Subagent and worktree"
description: Spawn a bounded-budget subagent in an isolated git worktree for parallel deep-dives.
---

# 18 · Subagent and worktree

## What it is

A subagent is a child agent loop with its own context window, its own
permission posture, and a bounded budget. It runs inside an isolated git
worktree so file edits do not collide with the parent.

The runtime spawns a subagent when:

- A planner emits a branch that warrants its own investigation
  (literature deep-dive on a sub-topic, ablation on a single
  hyperparameter).
- A skill explicitly requests one (e.g., `paper-writing` may spawn a
  subagent per section).

## Why it exists

So parallel work doesn't blow the parent's context. So independent
branches of work can be reviewed independently before merging.

## Invariants enforced

- A subagent inherits the parent's bright-line gates and budget cap, never
  loosens them.
- Worktrees are torn down on subagent completion (success or failure).
- Subagent results merge back into the parent via a structured handoff
  artifact, not raw stdout.

## Relation to other blocks

- Driven by: [01 (loop)](01-agent-loop.md).
- Coordinates with: [15 (cost router)](15-cost-router-and-budget.md) for
  budget propagation.

## Phase status

- **Phase 2**: ships when the ML domain shell needs parallel ablation
  runs.
