---
title: "Block 20: Eval harness"
description: Workflow + program evaluations plus the architectural-invariant test pack.
---

# 20 · Eval harness

## What it is

Three layers:

1. **Per-skill evals** — each skill ships a golden corpus + a rubric
   under `skills/<id>/eval/`. The harness runs the skill against the
   corpus and scores it on the rubric.
2. **Program evals** — cross-skill rubrics: reproducibility rate,
   citation drift, daemon backlog throughput, follow-up-paper hit rate.
3. **Architectural-invariant tests** — the contract tests that pin
   Polaris's runtime invariants: cross-model invariant, provenance
   invariant, bright-line refusal, mode taxonomy, skill loader.

## Why it exists

So Polaris stops shipping regressions. So the [Skill auto-creator](10-skill-auto-creator.md)
has a held-out signal to gate auto-promotions on. So sponsor reports
include real numbers, not vibes.

## Invariants enforced

- Eval runs are deterministic given the same model (seeds pinned, prompt
  cache disabled).
- Architectural-invariant tests are a separate test class — they run on
  every CI invocation, not just when a skill changes.

## Relation to other blocks

- Reads from: [16 (HIR)](16-observability-hir.md) for trajectory replay.
- Drives: [10 (skill auto-creator)](10-skill-auto-creator.md) gating.

## Phase status

- **Phase 1g**: ships the harness, the per-skill rubric for `research-lit`,
  and the architectural-invariant test pack.
