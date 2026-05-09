---
title: "Block 07: Permission bridge (research edition)"
description: The Lyra-style Permission Bridge with research-specific dangerous actions.
---

# 07 · Permission bridge

## What it is

The Permission Bridge mirrors Lyra's pattern: a mode-driven rule engine
that decides whether a tool call is `allow`, `ask`, or `deny`. The
research edition adds dangerous-action classes specific to scientific work:

| Class | Examples |
|---|---|
| `DATA_MUTATION` | Modify a dataset, label file, ground-truth manifest |
| `CITE_PUBLISH` | Submit to arXiv, push paper to a public repo |
| `PEER_CONTACT` | Email a reviewer, post on OpenReview, message a collaborator |
| `COMPUTE_SPEND` | Provision a paid GPU, raise an API quota |
| `IDENTITY_USE` | Speak as the user (rebuttals, reviews) |

## Why it exists

So writes are gated by policy, not by prompt language the model can
talk its way out of.

## Invariants enforced

- Bright-line classes (see [block 14](14-bright-line-gates.md)) always
  require human approval, regardless of permission mode.
- Decisions are emitted as `PermissionBridge.decision` HIR events.
- The mode-to-rule mapping is loaded from `.polaris/policy.yaml` and
  validated at session start.

## Relation to other blocks

- Drives: every tool call from [01 (loop)](01-agent-loop.md).
- Coordinates with: [14 (bright-line gates)](14-bright-line-gates.md).

## Phase status

- **Phase 1c**: ships modes, the rule engine, and the dangerous-action
  classifier.
