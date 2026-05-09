---
title: "ADR-004: Bright-line gates and bounded daemon autonomy"
description: A short, named list of irreversible actions that always pause for human approval — even in daemon mode, even at --yolo.
---

# ADR-004: Bright-line gates and bounded daemon autonomy

- **Status**: Accepted (Phase 0).
- **Date**: 2026-05-03.

## Context

Polaris runs continuously in daemon mode. This is the whole point — the
daemon picks the next viable task, runs it, escalates only on real
blockers. But "autonomous" cannot mean "unbounded." Some actions are
irreversible in ways the user cares deeply about: publishing under their
name, spending real money, contacting real humans, pushing to a public
repo.

We need a mechanism that:

1. Cannot be turned off by the model.
2. Cannot be turned off by `--yolo` or `--bypass`.
3. Is short enough to be readable in one screen.
4. Is named, so a HIR event can refer to it by id.

## Decision

**Polaris ships a fixed set of bright-line gates.** Every gate has a stable
id, a one-line description, and a default policy (always `escalate`). The
gate list is defined in code, not config; users cannot remove gates, only
add stricter overrides via `policy.yaml`.

Initial list (Phase 0):

| Gate id | Action class | Default policy |
|---|---|---|
| `BL-PUBLISH` | Submit to a venue, post to arXiv, push to a public repo | `escalate` |
| `BL-SPEND` | Spend real money (provisioning compute, paid API tier increase) | `escalate-if > $X` |
| `BL-CONTACT-HUMAN` | Send an email, open a PR, post to a forum, message a collaborator | `escalate` |
| `BL-GROUND-TRUTH-WRITE` | Modify a labelled dataset, ground-truth file, signed manifest | `escalate` |
| `BL-IDENTITY` | Speak as the user (rebuttals, reviews, peer correspondence) | `escalate` |

Escalation in daemon mode means: pause the task, write a structured ask
to `STATUS.md`, notify per the user's notification policy (email, Slack,
Lark, etc.), wait for an approval token.

## Consequences

**Easier**:

- Users can run the daemon without fearing "what if it just emailed my
  PI?" The answer is: it can't.
- The bright-line list doubles as a HIR event taxonomy — auditors can
  read the gate ledger and reconstruct every "would have been
  irreversible" decision.
- Sponsor reports can include "actions blocked by bright-line gates this
  quarter" as a first-class metric.

**Harder**:

- Daemon throughput drops on programs that legitimately need many of
  these actions (e.g., a heavy peer-review window). We mitigate with
  scoped pre-approvals (e.g., "approve all `BL-CONTACT-HUMAN` to
  reviewer-id-3 for the next 24h").
- We have to maintain the gate list in code, not config. We accept the
  rigidity in exchange for the safety guarantee.

## Alternatives rejected

- **(A) Permission modes only (Lyra-style).** Permission modes handle
  routine writes well. Bright lines are for actions that are dangerous
  even at `acceptEdits` — they need a separate, non-overridable layer.
- **(B) User-defined gates only.** Users will forget to add the obvious
  ones. The fixed list is the floor; user gates are additions.
- **(C) Always require human approval for everything (no daemon).** Then
  the daemon is useless. Bounded autonomy is the design goal.
