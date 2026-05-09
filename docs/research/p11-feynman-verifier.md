---
title: "Phase 11 — Feynman Verifier subagent (citation-level integrity gate)"
description: Dedicated Verifier subagent (different model family from both Executor and Reviewer) with the authority to remove unsourced claims; mandatory hop in any externalisable workflow.
---

# Phase 11 — Feynman Verifier subagent

P0–P7 ships an Executor + Reviewer cross-model pair plus a `ClaimGate`
that refuses claim release without a row in the Provenance Ledger.
This is excellent for *evaluative* and *provenance* work, but it
doesn't enforce *citation-level integrity* the way Feynman
([155](../../../docs/155-feynman-multi-agent-research-harness.md)) does
in production. Feynman's distinguishing posture is a structurally
separate Verifier subagent that *(a)* anchors every factual claim to a
specific source, *(b)* verifies every URL via `fetch_content`,
*(c)* removes — not flags — unsourced claims, and *(d)* refuses fake
certainty (no "verified" without underlying evidence).

P11 lands the Verifier as a third role in Polaris's adversarial
review pipeline. It is **a different model family from both the
Executor and the Reviewer** (extending the cross-family invariant to
three families, not two). Its output, `cited.md`, becomes a
mandatory hop on any path that produces an externalisable artefact.

## Scope

- **Verifier subagent definition** (new
  `polaris_skills.builtin.verifier.SKILL.md`):
    - Frontmatter: `name: verifier`, `thinking: medium`,
      `tools: read, web_search, fetch_content, …`,
      `output: cited.md`.
    - Body: Feynman's seven integrity commandments encoded as
      prompt-level constraints (anchor every claim, verify every
      URL, build numbered Sources section, remove unsourced claims,
      verify meaning not topic overlap, refuse fake certainty,
      result-provenance audit).
- **Citation-faithfulness checker** (new
  `polaris_skills.builtin.verifier.faithfulness`):
    - For every numeric claim, benchmark name, table cell, figure
      reference, dataset size, claim of improvement: confirm the
      cited source actually supports the specific number / quote /
      conclusion attached. *Topic overlap is insufficient.*
- **URL-or-it-didnt-happen rule** (new
  `polaris_skills.builtin.verifier.url_check`):
    - Every named tool, project, paper, product, or dataset must have
      a verifiable URL. If `fetch_content` cannot resolve, the
      reference is removed.
    - Dead-link recovery: search for archived versions, mirrors,
      updated links. If none found, remove the claim that depended
      on it.
- **Removed-Unsupported-Claims log** (new
  `polaris_skills.builtin.verifier.audit`):
    - Each removed claim recorded with: original text, reason for
      removal (no source / dead URL / source doesn't support claim),
      timestamp, verifier model family.
    - Stored at `<workspace>/<slug>/<slug>.removed_claims.md`.
    - Human can post-hoc review and appeal removals via a
      different-family second-pass verifier.
- **Workflow integration** (extends
  `polaris_core.orchestration`):
    - Existing skills gain a mandatory Verifier hop:
      `Researcher → draft.md → Reviewer → review.md → Verifier
      → cited.md → final/<slug>.md + provenance.md`.
    - The Verifier hop is non-bypassable in any non-yolo posture.
    - At yolo posture, the Verifier still runs but its removals are
      logged rather than blocking; the human accepts the risk
      explicitly.
- **Three-family cross-model invariant** (extends
  `polaris_core.permissions.invariants`):
    - Executor / Reviewer / Verifier must all be different model
      families.
    - In runtime configurations with only two families available,
      the Verifier and Reviewer can share *implementation* but **not
      reasoning context** — the Verifier prompt deliberately starts
      from the cited.md file plus research files, with no shared
      conversation state.

## Out of scope

- **Tone / style critique**. The Verifier is *integrity*, not
  *quality*. Style passes belong to Reviewer.
- **Adversarial-prompt-injection defence at the Verifier layer**.
  Existing prompt-injection defences ([22](../../../docs/22-guardrails-prompt-injection.md))
  cover this; Verifier inherits them.
- **Verifier-as-fact-checker for hallucinated entities at scale**.
  Verifier checks claims that *cite* sources; it does not look up
  every name to confirm existence (that's a separate fact-checking
  layer that may live in domain shells later).

## New bright lines

- **`BL-VERIFIER-BYPASSED`** — any externalisable artefact must pass
  Verifier before release. Bypass requires explicit HITL approval.
  Even at yolo posture, the Verifier *runs*; the bright line is
  triggered only if a human explicitly turns it off.
- **`BL-VERIFIER-CITED-OVERRIDE`** — manually editing `cited.md`
  after Verifier's pass (e.g., to restore a Verifier-removed claim
  the human disagrees with the removal of) is a bright-line action;
  the override + the original removal log are both preserved in the
  Provenance Ledger.

## Acceptance criteria

- **Zero externalised artefacts without `cited.md`**: every
  `outputs/<slug>.md` and `papers/<slug>.md` has a corresponding
  Verifier-produced `cited.md` upstream. Audit log proves
  100% coverage on a held-out 50-program test set.
- **Citation faithfulness on a held-out 100-claim sample**: ≥ 95%
  true-supports-statement (vs typically 60–80% for raw LLM-generated
  citation). Manually labelled.
- **URL liveness audit**: ≥ 99% of URLs in delivered artefacts
  resolve at delivery time; dead-link rate measured weekly.
- **Removed-Unsupported-Claims log non-empty**: realistic workloads
  produce non-zero removals — confirms the Verifier is doing
  meaningful work, not rubber-stamping.
- **Three-family invariant**: programmatic check at runtime that
  Executor, Reviewer, Verifier resolve to three different families.
  Runs that would violate this fail at `before_prompt_build`.

## Migration from existing P0–P7

The existing Reviewer continues its role: structural review,
weakness identification, severity-graded feedback (matching Feynman's
Reviewer at [155](../../../docs/155-feynman-multi-agent-research-harness.md) §Reviewer).
The Verifier is *added*, not substituted. Skills that previously
ended with `final/<slug>.md` now have a Verifier hop inserted before
delivery.

The existing `ClaimGate` continues to gate claim release at the
Provenance Ledger level. The Verifier complements: ClaimGate ensures
every claim has a *ledger row*; Verifier ensures every claim has a
*verifiably-supporting source*.

## Source artefacts

- [`/docs/155-feynman-multi-agent-research-harness.md`](../../../docs/155-feynman-multi-agent-research-harness.md)
- Adjacent verification chapters:
  [`/docs/11-verifier-evaluator-loops.md`](../../../docs/11-verifier-evaluator-loops.md),
  [`/docs/18-chain-of-verification-self-refine.md`](../../../docs/18-chain-of-verification-self-refine.md),
  [`/docs/21-llm-as-judge-trajectory-eval.md`](../../../docs/21-llm-as-judge-trajectory-eval.md),
  [`/docs/38-claw-eval.md`](../../../docs/38-claw-eval.md),
  [`/docs/115-evaluating-llm-systems.md`](../../../docs/115-evaluating-llm-systems.md),
  [`/docs/135-trustworthy-generation.md`](../../../docs/135-trustworthy-generation.md).

## Estimated effort

~2–3 weeks. The Verifier prompt + integrity rules are ~3 days; the
URL-check + faithfulness logic is ~1 week; workflow integration
across the existing 19 skills is ~1 week (mostly mechanical, but each
skill's `cited.md` insertion needs review).
