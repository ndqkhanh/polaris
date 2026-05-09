---
title: "Block 15: Cost router and budget"
description: Two-tier model routing (fast / smart) with per-program budget caps.
---

# 15 · Cost router and budget

## What it is

A model-selection layer that, on every loop iteration:

1. Decides whether the call should go to the fast (cheap) tier or the
   smart (expensive) tier, based on the active skill's declared
   `cost_tier`, the conversation hot-path heuristics, and the
   per-program budget remaining.
2. Caps spend at the program-level monthly budget defined in
   `policy.yaml`. When the cap is hit, the router downgrades to the
   cheapest available model and emits a `Budget.cap_hit` HIR event.

## Why it exists

So a multi-month research program does not silently cost a fortune. So
the cheap model handles routine drafting and the expensive model handles
review and proof-checking.

## Invariants enforced

- A budget cap can never be exceeded, even at `--yolo`.
- Tier downgrades are observable — every downgrade emits a HIR event.

## Relation to other blocks

- Driven by: [01 (loop)](01-agent-loop.md).
- Reads: per-program budget from [12 (research ops)](12-research-ops-layer.md).

## Phase status

- **Phase 1a**: ships the two-tier router and the budget enforcement
  shell. Per-skill cost-tier declarations land alongside the first
  workflow in Phase 1f.
