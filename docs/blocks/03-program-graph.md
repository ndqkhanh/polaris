---
title: "Block 03: Program graph"
description: Typed nodes and edges describing a research program. The primary unit of memory.
---

# 03 · Program graph

See [ADR-003](../concepts/adrs/adr-003-program-graph.md).

## What it is

A typed graph of `Program`, `Paper`, `Idea`, `Experiment`, `Claim` nodes
plus typed edges (`extends`, `contradicts`, `supports`, `invalidates`,
`addresses_gap`, `supersedes`, `inspired_by`, `tested_by`, `spawns`,
`shares`).

Persisted as filesystem-first JSONL under
`.polaris/programs/<slug>/graph/{nodes,edges}.jsonl`.

## Why it exists

So cross-paper, cross-time queries are first-class. So the daemon can
prioritise across an entire program backlog. So a researcher can `grep`
and `git diff` their program.

## Invariants enforced

- Every node has a stable `id`, a `kind`, and a `created_at`.
- Every edge references existing node ids; orphan edges are refused.
- Append-only — historical records are never mutated; corrections are new
  nodes that supersede prior ones.

## Relation to other blocks

- Built on top of: filesystem-first storage convention.
- Read by: [01 (loop)](01-agent-loop.md), [13 (daemon)](13-daemon-and-scheduler.md), every skill.
- Written by: every skill (via the Skill Engine's typed write helpers).

## Phase status

- **Phase 1b**: ships the schema, the JSONL store, and the basic `Program`
  / `Paper` / `Claim` node types.
