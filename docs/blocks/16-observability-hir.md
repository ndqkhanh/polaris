---
title: "Block 16: Observability HIR"
description: Typed event stream emitted as JSONL plus a cost ledger sidecar.
---

# 16 · Observability HIR

## What it is

The Polaris HIR (Harness IR) is a typed JSONL event stream emitted to
`.polaris/programs/<slug>/runs/<run_id>/events.jsonl`. Each event has a stable
`kind` (one of a small enum) plus a `payload`. Secrets are redacted at
emit time via a shared regex pack.

A cost-ledger sidecar (`cost.jsonl`) records every model call with
`tokens_in`, `tokens_out`, `cost_usd`, `tier`, and `model`.

## Why it exists

So a session is fully reconstructable from disk. So evals can pin
performance regressions to specific HIR sequences. So sponsor reports
can compute cost per claim.

## Invariants enforced

- Monotonic `ts` per emitter instance.
- Secrets-redaction at emit time, not at consumer time.
- Parent-dir auto-creation; the emitter never crashes the loop.

## Relation to other blocks

- Driven by: every other block.
- Read by: [10 (skill auto-creator)](10-skill-auto-creator.md),
  [12 (research ops)](12-research-ops-layer.md), [20 (eval harness)](20-eval-harness.md).

## Phase status

- **Phase 1a**: ships the JSONL emitter, the kind enum, the secrets
  redactor, and the cost ledger.
