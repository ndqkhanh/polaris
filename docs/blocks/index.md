---
title: Architectural blocks
description: Twenty per-component specs. One page per major component named in the plan.
---

# The twenty blocks

Polaris's runtime decomposes into twenty named blocks. Each block has the same
page shape:

- **What it is** — one paragraph.
- **Why it exists** — what problem the block solves.
- **Invariants it enforces** — what callers can rely on.
- **How it relates to other blocks** — incoming/outgoing dependencies.
- **Phase status** — what ships in which phase.

In Phase 0 every block is a stub with the right shape but no implementation.
Each block fills in as the corresponding code lands.

| # | Block | Phase |
|---|---|---|
| 01 | [Agent loop](01-agent-loop.md) | P1a |
| 02 | [Cross-model adversarial pair](02-cross-model-adversarial-pair.md) | P1a |
| 03 | [Program graph](03-program-graph.md) | P1b |
| 04 | [Research wiki](04-research-wiki.md) | P1b |
| 05 | [ReasoningBank](05-reasoning-bank.md) | P1b |
| 06 | [Provenance ledger](06-provenance-ledger.md) | P1b |
| 07 | [Permission bridge](07-permission-bridge-research-edition.md) | P1c |
| 08 | [Hooks and ClaimGate](08-hooks-and-claim-gate.md) | P1c |
| 09 | [Skill engine](09-skill-engine.md) | P1d |
| 10 | [Skill auto-creator](10-skill-auto-creator.md) | P7 |
| 11 | [Domain shell](11-domain-shell.md) | P2 |
| 12 | [Research ops layer](12-research-ops-layer.md) | P7 |
| 13 | [Daemon and scheduler](13-daemon-and-scheduler.md) | P7 |
| 14 | [Bright-line gates](14-bright-line-gates.md) | P1c |
| 15 | [Cost router and budget](15-cost-router-and-budget.md) | P1a |
| 16 | [Observability HIR](16-observability-hir.md) | P1a |
| 17 | [MCP adapter](17-mcp-adapter.md) | P1f |
| 18 | [Subagent and worktree](18-subagent-and-worktree.md) | P2 |
| 19 | [Verifier (cross-channel)](19-verifier-cross-channel.md) | P1g |
| 20 | [Eval harness](20-eval-harness.md) | P1g |
