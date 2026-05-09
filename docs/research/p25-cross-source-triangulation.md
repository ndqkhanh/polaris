---
title: "Phase 25 — Cross-source triangulation verifier"
description: Extend the P11 Verifier subagent with structural cross-source agreement checks before the LLM judge runs — disagreement is recorded, not hidden.
---

# Phase 25 — Cross-source triangulation verifier

[P11](p11-feynman-verifier.md) ships the Verifier subagent (Feynman
discipline). v2.1 needs the verifier to *understand source
heterogeneity* — when a claim's evidence spans a paper, a codebase,
and a dataset, agreement across those is dramatically stronger
evidence than three concurring papers from the same lab. P25 adds
source-aware triangulation as a P11 extension.

The structural-first pattern is borrowed from [Atlas-Research's
verifier](../../../atlas-research/docs/architecture.md): cheap
structural agreement check, then LLM judge only when the structural
pass is ambiguous.

See [`POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`](../../POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md)
§3 P25 for full deliverables.

## Scope

- **`polaris_evals.triangulation`** — `triangulate(claim,
  evidence_set) -> Verdict`, where `Verdict` ∈ {agree, disagree,
  partial, unverifiable}. Cheap structural pass on numerical
  thresholds, dataset versions, function signatures, version pins.
- **`polaris_evals.source_diversity`** — source-kind diversity
  metric (one paper-only finding ≠ paper + code + data finding).
- **Cross-source benchmark** (`polaris_evals.benchmarks.cross_source_v1`)
  — 200 claims with mixed-source evidence and ground-truth verdicts.
- **Verifier subagent extension** (`polaris_core.verifier.subagent`)
  — runs triangulation *before* the LLM judge. Disagreement is
  recorded explicitly in the Provenance Ledger.
- **Cross-source rubric** for the LLM judge
  (`polaris_core.verifier.rubrics.cross_source.md`).

## Polaris-specific design

1. **Structural triangulation is first.** A cheap pass over the
   bare facts of the claim (numbers, versions, identifiers) runs
   before any LLM judge. Most agreements / disagreements are
   structural and detectable without an LLM.
2. **Disagreement is data.** When sources disagree, the Provenance
   Ledger records the disagreement explicitly with both positions —
   the verifier never silently picks one.
3. **Cross-family invariant preserved.** Triangulation does not
   replace the cross-model adversarial pair; it composes with it.
   Reviewer audit still runs on the triangulated artefact.
4. **Tier asymmetry respected.** Two T1 sources agreeing outweighs
   five T3 sources agreeing; the rubric is explicit about this.

## Bright lines added

- `BL-VERIFIER-DISAGREEMENT` — cross-source disagreement that would
  change the claim's polarity (true ↔ false) escalates to HITL
  automatically.

## Success criteria

- Cross-source benchmark: ≥ 90% agreement-detection accuracy.
- False-disagreement rate ≤ 5%.
- Verifier triangulation step runs in p95 < 800ms before the LLM
  judge.
- Polarity-flipping disagreements caught with 100% recall on the
  held-out set.

## Cross-phase relations

- **Pre-requires**: P11 (verifier subagent), P22 (citation graph
  for cross-document agreement), P24 (trust tiers for asymmetric
  weighting).
- **Composes with**: P25 sits *between* triangulation (P11
  Verifier's existing single-source pass) and the LLM judge — it
  doesn't replace either.
- **Touches**: block 19 (verifier cross-channel) — the new
  structural pass is a cousin of the existing trace-channel
  cross-check.
