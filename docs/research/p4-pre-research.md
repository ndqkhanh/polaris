---
title: "Phase 4 — Pre-research"
description: Idea triage, program initialisation, grant proposal scaffolding.
---

# Phase 4 — Pre-research

P1-P3 assume a research question already exists. P4 backs up one step
and asks: *how does Polaris help formulate research programs in the
first place?*

This is the most novel phase in the roadmap because it leans hardest
on Polaris's two-model design — proposing ideas under one model and
adversarially attacking them under another, before either one becomes
a Question node.

## Scope

- **Idea triage skill** (`idea-triage`):
    - Operator dumps a list of half-formed ideas; Polaris does a quick
      lit-pulse for each (using P1's `research-lit`), gives each a
      novelty + tractability score backed by evidence, and returns a
      ranked short-list.
    - The reviewer model attacks each idea for over-claim, scope
      creep, and existing prior art before it can be promoted to a
      Question.
- **Program initialiser skill** (`program-init`):
    - Given a chosen idea, scaffold a Program graph node, an initial
      Question node, and a 4-week backlog of Tasks.
    - Pre-register the experimental plan into a `pre_registration.md`
      wiki page (tagged `pre-reg`) — useful for venues that reward
      pre-registration.
- **Grant proposal scaffolder** (`draft-grant`):
    - Lifts the same evidence chain as `draft-preprint` (P3) but
      structured for funder formats. Bright-lined for submission.

## Out of scope

- Funder-specific compliance rules (each agency is its own snowflake;
  we only generate a starting point).
- Multi-program portfolio management (P7's daemon territory).

## New bright lines

- `BL-GRANT-SUBMIT` — submitting a grant application or modification.
- `BL-IRB-SUBMIT` — submitting to an institutional review board (US
  IRB / EU equivalent / similar) where the application carries legal
  weight.

## Acceptance criteria

- `idea-triage --once` against a five-idea backlog returns a ranked
  short-list whose top entry's reviewer attack passes the faithfulness
  rubric.
- `program-init` produces a fully-populated program directory whose
  `polaris_evals.run_program_evals` passes from the very first turn.

## Estimated effort

~3 weeks. The idea-triage adversarial loop is the technical interest;
everything else is composition of P1-P3 primitives.
