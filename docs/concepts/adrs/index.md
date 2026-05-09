---
title: ADRs
description: The five foundational architecture decisions for Polaris.
---

# Architecture Decision Records

Five decisions, locked in at Phase 0. These are the things future phases do
**not** revisit without an ADR-N+1 that explicitly supersedes one of them.

| ADR | Title |
|---|---|
| [ADR-001](adr-001-independent-runtime.md) | Independent runtime — no Lyra dependency |
| [ADR-002](adr-002-cross-model-adversarial-pair.md) | Cross-model adversarial pair |
| [ADR-003](adr-003-program-graph.md) | Program Graph as primary memory unit |
| [ADR-004](adr-004-bright-line-gates.md) | Bright-line gates and bounded daemon autonomy |
| [ADR-005](adr-005-skill-format.md) | Skill format = Markdown SKILL.md + optional Python tool |

## ADR template

Each ADR follows the same shape:

- **Status**: proposed / accepted / superseded.
- **Context**: what problem we're solving and what alternatives exist.
- **Decision**: the choice we're making, in one sentence.
- **Consequences**: what becomes easier and what becomes harder.
- **Alternatives rejected**: each alt with one paragraph on why not.
