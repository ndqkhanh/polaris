---
title: "ADR-002: Cross-model adversarial pair"
description: The reviewer model must be a different family than the executor. Enforced at the runtime layer.
---

# ADR-002: Cross-model adversarial pair

- **Status**: Accepted (Phase 0).
- **Date**: 2026-05-03.

## Context

ARIS demonstrated that cross-model collaboration (Claude executes, GPT
reviews) consistently catches issues the executor alone misses. The
intuition is borrowed from adversarial bandits: a single model reviewing
its own output produces predictable noise; a different model probes the
weaknesses the executor did not anticipate.

ARIS treats the cross-model pair as an opt-in convention. Polaris treats it
as a runtime invariant.

## Decision

**Every "judge" or "review" call MUST be routed to a model whose family
differs from the executor.** The runtime refuses to dispatch a same-family
review and emits a `CrossModelInvariantError`.

The invariant is configurable in two narrow ways:

1. The user can supply explicit `executor` and `reviewer` model IDs as long
   as their family tags differ.
2. The user can pass `--allow-self-review` to bypass it for one turn,
   which logs a `SelfReviewBypass` HIR event and is rejected in `daemon`
   posture by default.

## Consequences

**Easier**:

- "Did the model just hallucinate a citation?" gets answered by a different
  model that does not share the hallucination prior.
- Pass-rate metrics are honest. We never have the same model marking its
  own homework.
- Cost routing becomes structural: the cheap model executes, the expensive
  model reviews. (Or vice versa.)

**Harder**:

- The user must configure two model providers, not one.
- We cannot run Polaris with one local model only. Workaround: pair a local
  model with a small remote one (DeepSeek, Kimi, Together) for review.
- Tests need a `MockExecutorLLM` AND a `MockReviewerLLM` to stand up
  the pair.

## Alternatives rejected

- **(A) Convention, not invariant.** ARIS's approach. We chose stricter
  because Polaris runs unattended in daemon mode, and "reviewer set to the
  executor by mistake" is a silent failure mode we cannot accept.
- **(B) Two seats of the same model with different temperatures.**
  Doesn't break the prior. Same family means same blind spots.
- **(C) Self-consistency / N-best with majority vote.** Smooths noise but
  doesn't probe weaknesses. Compatible with the cross-model pair, not a
  substitute.
