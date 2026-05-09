---
title: "Phase 5 — Post-acceptance"
description: Review-response, camera-ready, archival, and impact tracking workflows.
---

# Phase 5 — Post-acceptance

P3 covers the moment of submission. P5 picks up the day after a paper
is conditionally accepted (or rejected with a chance to resubmit) and
walks Polaris through the post-acceptance lifecycle.

## Scope

- **Review-response skill** (`respond-to-reviews`):
    - Parse reviewer comments into a graph of `ReviewerConcern` nodes.
    - Cross-link each concern to the claim it touches (provenance
      lookup) and to the experiment that produced the evidence.
    - Draft per-concern responses with the cross-family reviewer
      auditing the response for *responsiveness* (does it address the
      concern?) and *honesty* (does it admit limitations rather than
      paper over them?).
- **Camera-ready skill** (`camera-ready`):
    - Apply final-version diffs (acknowledgements, repo links,
      reproducibility appendix) without losing provenance.
    - Re-run `polaris_evals.run_program_evals` against the final version
      and refuse to ship if any check regressed since submission.
- **Archival skill** (`archive-program`):
    - Snapshot the program graph + wiki + ledger + lab notebook into a
      tar that can be re-opened by a future Polaris with the same `program_dir`.
- **Impact tracker** (`track-impact`):
    - Periodic background skill that watches citation services for new
      mentions of the published claim ids and appends them to the
      ledger as `cited_by` edges.

## Out of scope

- Full DOI minting / rights management (handled by the venue).
- Press / media outreach (deliberately out of scope; we don't want
  Polaris drafting press releases in P5).

## New bright lines

- `BL-CAMERA-READY-SHIP` — uploading the final accepted version (the
  one with the canonical DOI). Distinct from the submit bright line
  because the consequences are bigger (paper of record).
- `BL-RETRACTION` — initiating a retraction or correction notice.

## Acceptance criteria

- `respond-to-reviews` run against a synthetic three-reviewer set
  produces a per-concern response with cross-family audit and at least
  one updated experiment in the lab notebook.
- `archive-program` round-trips: reopen the archive, run
  `polaris_evals.run_program_evals`, and observe identical scores.

## Estimated effort

~3 weeks. The review-response loop is the most interesting; the rest
is plumbing on top of P1-P3 primitives.
