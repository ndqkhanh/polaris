---
title: "ADR-003: Program Graph as primary memory unit"
description: The unit of Polaris memory is a research program, not a paper or a session.
---

# ADR-003: Program Graph as primary memory unit

- **Status**: Accepted (Phase 0).
- **Date**: 2026-05-03.

## Context

ARIS's Research Wiki accumulates papers, ideas, experiments, and claims —
but the wiki is per-project. Two papers in the same long-running line of
work cannot share a wiki without manual symlinks; cross-paper reasoning
is not first-class.

A real research lab does not think in single papers. It thinks in
**programs** — multi-paper, multi-year arcs with shared infrastructure,
shared collaborators, evolving claim sets, and detectable contradictions
between own papers.

## Decision

**The primary unit of Polaris memory is a `Program` node.** Every Paper, Idea,
Experiment, Claim, and Trajectory hangs off a Program. Programs can have
parent/child Programs (sub-programs). The Program Graph is the durable
artifact: the wiki, the reasoning bank, and the provenance ledger are all
**views** over it.

Schema (Phase 0 sketch — formalised in Phase 1b):

```
Program (id, title, domain, status, created_at, owner)
  -> contains -> Paper, Idea, Experiment, Claim
  -> spawns -> Program (sub-program)
  -> shares -> Resource (compute, dataset, collaborator)
  -> contradicts -> Program (own-program contradiction detection)
```

Files on disk:

```
.polaris/programs/<slug>/
  PROGRAM.md
  graph/
    nodes.jsonl       (typed entries, one per node)
    edges.jsonl       (typed edges, one per relation)
  ...
```

## Consequences

**Easier**:

- Cross-paper queries: "what claims do I make in Paper A that contradict
  claims in Paper B?" becomes a graph query.
- Sub-programs let a long arc decompose into shippable papers without
  losing the arc.
- The daemon can prioritise across an entire program backlog, not just
  one paper's TODOs.

**Harder**:

- More schema to maintain than a per-project wiki.
- Onboarding a brand-new user starts with `polaris init <program>` instead of
  "just run a command." We accept the friction.
- Migrating from an ARIS wiki requires an importer (Phase 4 or later).

## Alternatives rejected

- **(A) Per-project wiki only (ARIS-style).** Loses cross-paper reasoning.
- **(B) Single-user global graph.** Too coarse — papers from unrelated
  programs would share a memory and cross-pollute.
- **(C) RDF / triplestore.** Heavyweight; we want filesystem-first JSONL
  so a user can `grep` and `git diff` their program.
