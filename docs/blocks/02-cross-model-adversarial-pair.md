---
title: "Block 02: Cross-model adversarial pair"
description: Executor and reviewer models must be different families. Enforced at the runtime layer.
---

# 02 · Cross-model adversarial pair

See [ADR-002](../concepts/adrs/adr-002-cross-model-adversarial-pair.md) for
the full rationale.

## What it is

A runtime guarantee that any "judge" or "review" call is dispatched to a
model whose `family_tag` differs from the executor's. Same-family review
raises `CrossModelInvariantError`.

## Why it exists

Self-play converges to local minima. Cross-family review actively probes
weaknesses the executor's prior does not anticipate.

## Invariants enforced

- `executor.family != reviewer.family`, always.
- A `--allow-self-review` bypass logs `SelfReviewBypass` HIR and is rejected
  in `daemon` posture by default.
- The `family_tag` registry is bundled with the model provider list and is
  not user-overridable.

## Relation to other blocks

- Consumed by [01 (loop)](01-agent-loop.md).
- Configured via `policy.yaml` and `--executor` / `--reviewer` CLI flags.

## Phase status

- **Phase 1a**: ships the model registry with family tags and the
  invariant check.
