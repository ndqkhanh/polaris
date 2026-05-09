---
title: "ADR-001: Independent runtime, no Lyra dependency"
description: Polaris mirrors proven patterns from Lyra but does not import any Lyra code.
---

# ADR-001: Independent runtime, no Lyra dependency

- **Status**: Accepted (Phase 0).
- **Date**: 2026-05-03.

## Context

[Lyra](../../../../lyra/) is a mature CLI coding-agent runtime that lives in
the same monorepo. It ships fourteen architectural blocks, including most
of the substrate Polaris needs (Agent Loop, Permission Bridge, ReasoningBank,
Research Wiki, Skill Engine, HIR observability). The obvious move would be
to make Polaris an `polaris_cli` that imports `lyra_core`.

We chose not to.

## Decision

**Polaris has its own runtime.** No package under `polaris_*` imports `lyra_*`.
Where Lyra has solved a problem, we **mirror the pattern** — class shapes,
file formats, naming — but write fresh code.

## Consequences

**Easier**:

- Polaris can evolve at its own pace. Lyra is a coding harness; Polaris is a
  research harness. Their hot paths will diverge, and a shared runtime
  would force every change to consider both surfaces.
- Polaris can ship as a standalone install (`pip install polaris`) without
  pulling Lyra into the dependency tree.
- Polaris's invariants (cross-model rule, provenance rule, bright-line rule)
  can be enforced at the runtime layer instead of bolted on.

**Harder**:

- We will rewrite code that already works in Lyra. ReasoningBank, Permission
  Bridge, Skill Engine, HIR — all of these get fresh implementations.
- Two codebases to maintain. Bug fixes do not auto-propagate.

## Alternatives rejected

- **(A) Depend on `lyra-core` as a library.** Forces every Polaris change to
  consider Lyra's coding-harness invariants. Rejected.
- **(B) Fork Lyra.** Even more code to maintain, with no clear win over
  pattern-mirroring.
- **(C) Extract a shared `harness-core` and have both depend on it.**
  Tempting, but premature: we don't yet know which seams matter. Revisit
  in P5+ once Polaris has shipped a few real workflows.

## What "mirror the pattern" means

We copy:

- The four-mode taxonomy (`edit_automatically`, `ask_before_edits`,
  `plan_mode`, `auto_mode`) verbatim, including the legacy alias remap.
- The Permission Bridge shape (modes + rule engine + bright-line gates).
- The ReasoningBank entity model (Trajectory, Lesson, polarity).
- The Research Wiki entity model (paper, idea, experiment, claim) plus
  typed edges.
- The HIR event shape (typed kind enum, monotonic ts, secrets-redacted
  payload, JSONL on disk).
- The Skill Engine convention (SKILL.md frontmatter + optional Python tool).

We do not copy code. Each is a fresh implementation in `polaris_core`.
