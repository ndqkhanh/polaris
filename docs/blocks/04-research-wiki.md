---
title: "Block 04: Research wiki"
description: Per-program human-readable knowledge base. A view over the Program Graph.
---

# 04 · Research wiki

## What it is

A per-program, human-readable knowledge base inspired by ARIS's Research
Wiki and Karpathy's LLM Wiki. The wiki is a **view** over the
[Program Graph](03-program-graph.md): each Paper node renders as
`wiki/papers/<slug>.md`, each Idea as `wiki/ideas/<id>.md`, etc.

## Why it exists

Researchers think in pages, not graph nodes. The wiki makes the graph
browsable, diff-able, and PR-able.

## Invariants enforced

- Pages are deterministic renders of graph nodes — re-running the renderer
  produces byte-identical output.
- Failed ideas appear in `wiki/ideas/_failed/` as anti-repetition memory.
- Cross-references between pages use stable `wiki:<entity>:<id>` URIs.

## Relation to other blocks

- Reads from: [03 (program graph)](03-program-graph.md).
- Consumed by: every workflow skill (literature survey, idea creator, etc.).

## Phase status

- **Phase 1b**: ships the renderer for `Paper` and `Claim` nodes.
- Later phases add `Idea`, `Experiment`, and the failed-ideas index.
