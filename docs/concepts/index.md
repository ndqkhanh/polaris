---
title: Core concepts
description: The five foundational ADRs and the twenty architectural blocks they imply.
---

# Concepts

Polaris has two layers of design documentation:

1. **ADRs** — five foundational decisions, the "why" behind the runtime.
   These are short and opinionated. Read all five before reading any
   block spec.
2. **Architectural blocks** — twenty per-component specs, the "how" of
   each subsystem. Each block has its own page under
   [`blocks/`](../blocks/index.md).

## Read the ADRs first

| ADR | What it locks in |
|---|---|
| [ADR-001](adrs/adr-001-independent-runtime.md) | Polaris does not depend on Lyra. We mirror patterns; we do not import code. |
| [ADR-002](adrs/adr-002-cross-model-adversarial-pair.md) | Executor and reviewer must be different model families. |
| [ADR-003](adrs/adr-003-program-graph.md) | The unit of memory is a research **program**, not a paper. |
| [ADR-004](adrs/adr-004-bright-line-gates.md) | A short list of irreversible actions always pause for human approval. |
| [ADR-005](adrs/adr-005-skill-format.md) | A skill is a Markdown SKILL.md plus an optional Python tool module. |

## Then walk the blocks

Twenty per-component specs under [`blocks/`](../blocks/index.md). Each
block has the same shape: **what it is**, **why it exists**,
**invariants it enforces**, **how it relates to other blocks**.
