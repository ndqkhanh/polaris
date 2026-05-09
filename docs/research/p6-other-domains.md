---
title: "Phase 6 — Other domains"
description: Biomedical, math, physics, social science, and engineering shells.
---

# Phase 6 — Other domains

P2 ships the ML domain shell. P6 builds the others on the same
template, each with its own evidence kinds, citation conventions,
ethics gates, and eval rubrics. The goal is breadth without losing the
invariants that hold across all domains.

We deliberately do all five in one phase rather than five separate
phases because:

1. The shared `polaris_domains` skeleton is hardened by exercising it
   against multiple verticals at once.
2. Cross-domain claims (e.g. ML+biomed) become tractable when both
   shells exist, not when one trails by months.

## Domain shells

### Biomedical (`polaris_domains.biomed`)

- Evidence kinds: `clinical_trial`, `dataset_with_consent`,
  `cohort_definition`, `gwas_summary_stat`.
- Citation: PubMed id, ClinicalTrials.gov id, dbGaP accession.
- Ethics gates: HIPAA flag, IRB-approval requirement, animal-use
  flag, dual-use research flag.
- Bright lines: `BL-PHI-EXPOSURE`, `BL-DUAL-USE-PROPAGATE`,
  `BL-CLINICAL-CLAIM` (any claim about a clinical outcome must cite a
  human-trial or pre-registered observational study).

### Mathematics (`polaris_domains.math`)

- Evidence kinds: `proof_step`, `lemma_node`, `formal_check`
  (Lean / Coq / Isabelle script + output hash).
- Citation: arXiv id, MathSciNet id, zbMath id, Lean repo + commit.
- Bright lines: `BL-PROOF-PUBLISH` (publishing a "theorem" without a
  formal-checker pass).

### Physics (`polaris_domains.physics`)

- Evidence kinds: `experiment_run`, `simulation_run`,
  `theory_derivation`, `apparatus_calibration`.
- Citation: arXiv id, Inspire-HEP id, PDG entry.
- Bright lines: `BL-RADIATION-PERMIT`, `BL-FIRMWARE-FLASH`.

### Social science (`polaris_domains.social`)

- Evidence kinds: `survey_run`, `observational_panel`, `experiment_run`,
  `qualitative_interview` (with consent metadata).
- Citation: SSRN id, OSF registry id, replication package id.
- Bright lines: `BL-IRB-SUBMIT` (already shipped in P4 but applies
  here too), `BL-RESPONDENT-PII`, `BL-FIELD-EXPERIMENT-LIVE`.

### Engineering (`polaris_domains.eng`)

- Evidence kinds: `cad_artifact`, `simulation_run`, `bench_test`,
  `field_test`, `safety_certification`.
- Citation: ASME / IEEE proceedings, patent number.
- Bright lines: `BL-FIELD-DEPLOY`, `BL-SAFETY-CRITICAL-CHANGE`,
  `BL-FIRMWARE-FLASH` (shared with physics).

## Shared deliverables

- A single `polaris_domains.base.DomainShell` ABC with hooks for evidence
  registration, citation parsing, ethics-gate composition, and eval
  rubric overlay.
- Per-domain SKILL.md skills tagged with the matching shell so the
  CLI's `/skills` command can filter by domain.

## Acceptance criteria

- Each shell exposes at least one end-to-end workflow (typically
  literature survey + a domain-specific deliverable) that passes
  `polaris_evals.run_program_evals`.
- The bright-line set is non-overlapping across domains except where
  intentionally shared (`BL-IRB-SUBMIT`, `BL-FIRMWARE-FLASH`).

## Estimated effort

~6 weeks for all five. Most cost is in domain-specific evidence
loaders + citation parsers; the shell skeleton itself is small.
