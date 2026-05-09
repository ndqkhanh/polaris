---
title: "Block 01: Agent loop"
description: The model-tool-observe-repeat core, with cross-model reviewer hook.
---

# 01 · Agent loop

## What it is

The control loop at the heart of every Polaris session. One iteration:

1. Build a request from the conversation, the active skill set, and the
   program-graph context.
2. Call the **executor model**.
3. If the executor emits tool calls, dispatch them through the Permission
   Bridge and Hooks; collect results.
4. Optionally call the **reviewer model** (different family — see
   [block 02](02-cross-model-adversarial-pair.md)) to audit the output.
5. Emit HIR events for every step.
6. Update memory (Program Graph, ReasoningBank, Provenance Ledger).

## Why it exists

Every other block is consumed by this loop. Centralising the loop ensures
invariants (provenance, cross-model, bright-line) fire consistently no
matter which skill is active.

## Invariants enforced

- Every iteration emits `AgentLoop.start`, `AgentLoop.step`, `AgentLoop.end`
  HIR events.
- The reviewer call is non-optional when the active skill declares
  `reviewer: required` in its frontmatter.
- A loop iteration that hits a bright-line gate halts and emits
  `BrightLine.escalate`.

## Relation to other blocks

- Drives: [02](02-cross-model-adversarial-pair.md),
  [07](07-permission-bridge-research-edition.md),
  [08](08-hooks-and-claim-gate.md),
  [09](09-skill-engine.md), [16](16-observability-hir.md).
- Reads from: [03](03-program-graph.md), [05](05-reasoning-bank.md).
- Writes to: [04](04-research-wiki.md), [06](06-provenance-ledger.md).

## Phase status

- **Phase 1a**: ships the loop with executor + reviewer, HIR emission, basic
  Permission Bridge integration.
- Later phases extend with subagent dispatch, skill auto-creator hooks,
  daemon-mode arbitration.
