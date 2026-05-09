---
title: "Block 12: Research ops layer"
description: Compute budget, lab notebook, collaborator handoff, sponsor reports.
---

# 12 · Research ops layer

## What it is

The operational substrate every working scientist needs. ARIS does not
have these; Polaris treats them as first-class blocks:

- **Compute budget** — track spend per experiment, per program, per
  sponsor. Enforce caps via the Permission Bridge.
- **Lab notebook** — durable, append-only, signed entries that the daemon
  writes as it works. Doubles as an audit trail.
- **Collaborator handoff** — shared backlog views, role assignments, status
  snapshots that a collaborator can read without learning Polaris internals.
- **Sponsor reports** — auto-generated quarterly summaries with milestones,
  asks, and a list of bright-line escalations.
- **IRB / ethics tracking** — pre-research scoping that gates dangerous
  tools.

## Why it exists

So the daemon does useful work without becoming opaque. So a PI can hand
a program to a postdoc and have the postdoc read the lab notebook to
catch up.

## Invariants enforced

- Lab notebook entries are append-only and signed (HMAC over content + ts).
- Sponsor reports are deterministic — re-running the renderer produces
  byte-identical output for the same period.

## Relation to other blocks

- Reads from: [03 (program graph)](03-program-graph.md), [16 (HIR)](16-observability-hir.md).
- Adds gates to: [07 (permission bridge)](07-permission-bridge-research-edition.md).

## Phase status

- **Phase 7**: ships the full layer. Earlier phases write the HIR events
  the layer eventually summarises.
