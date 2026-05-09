---
name: "experiment-lifecycle"
description: "Design, run, and analyse one experimental cycle (ML or related)."
version: "0.1.0"
when_to_use: "When the program has a hypothesis to test and needs the full design → run → analyse loop with provenance."
requires_evidence: true
tools_module: "tools"
bright_lines: ["BL-LARGE-RUN", "BL-DATASET-PII", "BL-CHECKPOINT-PUBLISH"]
---

# experiment-lifecycle

Run one full experimental cycle for an open hypothesis. Designed for
ML-shaped work but the structure transfers to any field where an
experiment has (a) a hypothesis, (b) a numerical comparison, and (c)
an artefact.

## Steps

1. **Design.** `design_experiment(hypothesis, baselines)` creates an
   `Experiment` graph node and writes the design document to the wiki
   (`design-<exp_id>.md`). The design document includes the hypothesis,
   the experimental matrix (baselines + variants), the evaluation
   metric, the power analysis, and the stop conditions.
2. **Open run.** `open_run(run_id, recipe)` opens a lab-notebook entry,
   recording the recipe (config, dataset id, code commit) for
   reproducibility.
3. **Record metrics.** `record_metrics(run_id, metrics, artefact_hashes)`
   closes the run with the measured numbers.
4. **Analyse.** `analyse_runs(run_ids)` produces an analysis page in
   the wiki, an aggregated metrics summary, and proposes follow-up
   tasks (added as `Task` graph nodes).
5. **Emit claims.** `emit_experiment_claim(claim_id, text, run_ids)`
   appends to the provenance ledger with `model_run` evidence locators
   pointing at the lab-notebook rows.

The reviewer model audits each emitted claim against its run evidence;
ClaimGate refuses any claim without provenance.

## Out of scope

- Multi-machine orchestration (Phase 7).
- Hyperparameter sweeps beyond a small grid.
- Synthetic-data generation (deferred to biomed shell, P6).
