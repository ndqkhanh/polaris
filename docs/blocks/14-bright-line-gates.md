---
title: "Block 14: Bright-line gates"
description: A short, named list of irreversible actions that always pause for human approval.
---

# 14 · Bright-line gates

See [ADR-004](../concepts/adrs/adr-004-bright-line-gates.md) for the full
rationale and the initial gate list.

## What it is

A fixed-in-code list of irreversible-action classes (publish, spend,
contact-human, ground-truth-write, identity-use). Every gate has a stable
id, a one-line description, and a default policy of `escalate`.

## Why it exists

So the daemon can run unattended without the user fearing
"what if it just emailed my PI?" The answer is: it can't, by design.

## Invariants enforced

- The gate list is in code, not config. Users add stricter overrides via
  `policy.yaml`; they cannot remove gates.
- Bypass paths (`--yolo`, `--bypass`) do not affect bright-line gates.
- An escalation always emits a `BrightLine.escalate` HIR event with the
  gate id, the call site, and the action signature.

## Relation to other blocks

- Coordinates with: [07 (permission bridge)](07-permission-bridge-research-edition.md).
- Drives escalation in: [13 (daemon)](13-daemon-and-scheduler.md).
- Audited by: [12 (research ops)](12-research-ops-layer.md) sponsor reports.

## Phase status

- **Phase 1c**: ships the gate list, the escalation event, and the
  rejection-of-bypass logic.
