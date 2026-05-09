---
title: "Block 08: Hooks and ClaimGate"
description: Pre/post tool-use hooks plus a ClaimGate that refuses to ship a claim without provenance.
---

# 08 · Hooks and ClaimGate

## What it is

Two surfaces:

1. **Pre/post tool-use hooks** — Lyra-style lifecycle bus. Subscribers can
   reject a tool call, mutate its arguments, or annotate the result.
2. **ClaimGate** — a specialised hook that fires on every artifact write
   and refuses the write unless every emitted claim has a row in the
   [Provenance Ledger](06-provenance-ledger.md).

## Why it exists

Discipline lives in deterministic Python that runs on lifecycle events,
not in prompt language the model can ignore.

## Invariants enforced

- A subscriber that raises is logged once, demoted from the broadcast
  for that emit, and every other subscriber still receives the event.
  Hooks must never break the caller's cascade.
- ClaimGate refusal is final — the artifact is not written, the claim is
  rolled back, and the loop receives a `ClaimGate.reject` event.

## Relation to other blocks

- Subscribers include: [11 (domain shells)](11-domain-shell.md) (e.g., bio
  shell adds a "no PHI in output" hook), [12 (research ops)](12-research-ops-layer.md)
  (compute-budget hook).
- ClaimGate consumes: [06 (provenance ledger)](06-provenance-ledger.md).

## Phase status

- **Phase 1c**: ships the lifecycle bus and the ClaimGate.
