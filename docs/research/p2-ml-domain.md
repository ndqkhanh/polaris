---
title: "Phase 2 — ML domain + experiments"
description: Building Polaris's first deep-vertical: the ML domain shell with experiment lifecycle.
---

# Phase 2 — ML domain + experiments

P1 gave Polaris a generic runtime and a literature-survey workflow that
works in any field. P2 picks **ML** as the first deep vertical because
(a) it's where today's foundation models can verify the most claims
end-to-end, and (b) its evaluation conventions (held-out test sets,
cross-validation, ablations) translate cleanly to Polaris's existing
faithfulness + coverage + invariant checks.

## Scope

- **Domain shell** (block 11): `polaris_domains.ml`
    - Evidence kinds: `dataset`, `model_run`, `metric`, `ablation`.
    - Citation conventions: arXiv id, OpenReview id, Hugging Face
      model card slug.
    - Ethics gates: dataset license check, dataset PII flag,
      compute-vs-impact justification for runs over a configurable
      USD/CO₂ threshold.
    - Eval rubric overlays: dataset-leakage check, fair-comparison
      check (same train budget across baselines).
- **Experiment lifecycle skill** (`experiment-design`, `experiment-run`,
  `experiment-analyse`):
    1. *Design:* hypothesis → experimental matrix → power analysis.
    2. *Run:* dispatch through MCP-wrapped trainer (PyTorch /
       Lightning / TRL) with per-run lab-notebook entry.
    3. *Analyse:* aggregate metrics, run statistical significance
       tests, write ablation table, propose follow-ups.
- **Lab notebook** (block 12 partial): one entry per run, including
  recipe, env, metrics, artefact hash, and reviewer audit verdict.
- **Compute budget enforcement** (block 15 partial): per-program USD
  cap; runs that would exceed the cap escalate via the bright-line
  bridge (see new `BL-LARGE-RUN` already shipped in P1c).

## Out of scope

- Multi-machine / distributed orchestration (P7's job).
- Auto-hyperparameter sweeps beyond a small grid (a deliberate cliff
  to keep budget tractable until daemon mode lands).
- Direct dataset *generation* (deferred to P6's biomed shell where
  synthetic-data has clearer provenance rules).

## New bright lines

- `BL-DATASET-PII` — uploading or training on a dataset flagged
  potentially-PII without an opt-in lineage record.
- `BL-CHECKPOINT-PUBLISH` — pushing model weights to a public model
  hub (already covered by `BL-PUBLISH-PREPRINT`'s sibling rule, but we
  spell it out here so the ML shell can hook it).

## Acceptance criteria

- An end-to-end test runs the `experiment-design` → `experiment-run` →
  `experiment-analyse` pipeline against a deterministic toy dataset and
  produces (a) a lab-notebook page, (b) at least one Result graph node,
  (c) at least one provenance-backed Claim with cross-family review.
- The `polaris-evals` faithfulness rubric is extended with a `dataset
  leakage` check that fails if a Claim references a metric computed
  over a dataset whose `train_split` overlaps the evidence's
  `eval_split`.
- The compute-budget cap raises `BL-LARGE-RUN` when a run's projected
  cost exceeds the configured threshold.

## Estimated effort

~4 weeks of focused engineering, dominated by the trainer-MCP wrapper
and the ablation analysis. The experiment lifecycle itself is a thin
orchestration on top of P1c hooks + P1f workflow patterns.
