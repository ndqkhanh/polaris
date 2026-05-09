---
title: "Phase 3 — Writing + submission"
description: Drafting, review-readying, and submitting research artefacts (preprints, papers, blog posts).
---

# Phase 3 — Writing + submission

Once Polaris can run experiments (P2), the next pressure point is turning
a program into a written artefact a human can read, cite, and submit
somewhere. P3 focuses on the write-up loop while keeping the
"publish" act behind a bright line.

## Scope

- **Drafting skills**:
    - `draft-preprint` — full long-form draft (intro, related work,
      method, experiments, discussion). Uses synthesis pages from P1
      and lab-notebook entries from P2 as the evidence chain.
    - `draft-blog-post` — short-form summary, same provenance rules.
    - `draft-talk-outline` — slide outline + speaker notes; reuses the
      synthesis but compresses to one bullet per claim.
- **Self-review skills**:
    - `review-anonymity` — flag identifying details that violate
      double-blind review.
    - `review-claim-coverage` — runs `polaris_evals.score_claim_coverage`
      and surfaces uncovered sentences for the human to either remove
      or attach evidence.
    - `review-related-work` — checks that every cited paper has an
      open Paper node and an evidence chain to a real claim.
- **Submission skills** (gated by bright lines):
    - `submit-arxiv`, `submit-openreview`, `submit-conference`. Each is
      a thin wrapper that constructs the payload, presents it to the
      human, and only fires the upload after explicit confirmation.

## Out of scope

- Format-specific LaTeX/typesetting plumbing beyond a minimal pandoc
  pipeline. Conference templates (NeurIPS / ICML / ACL) get their own
  domain modules in P6 if needed.
- Grant proposal drafting (deferred to P4 pre-research).

## New bright lines

- `BL-AUTHORSHIP-DECLARE` — adding any human (other than the
  invoking operator) to an author list without their explicit
  written confirmation.
- `BL-EMBARGO-VIOLATION` — submitting to a venue whose embargo policy
  conflicts with already-public artefacts.

## Acceptance criteria

- An end-to-end test runs `draft-preprint` against a P1+P2 program and
  produces (a) a draft markdown file in the program dir, (b) every
  cited claim is in the provenance ledger, (c)
  `polaris_evals.run_program_evals` passes against the resulting draft.
- `submit-arxiv` in `--once` mode escalates the bright line and
  returns without uploading; an integration smoke test verifies the
  escalation HIR event was emitted.

## Estimated effort

~3 weeks. Dominated by the long-form drafting prompts and the
self-review skills. Submission wrappers are small; the bulk of the
work is making sure provenance survives the prose-generation step.
