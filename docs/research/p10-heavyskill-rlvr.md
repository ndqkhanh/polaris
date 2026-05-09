---
title: "Phase 10 — HeavySkill inner skill + RLVR pipeline"
description: Internalise parallel-reasoning-with-deliberation as a default inner skill; add the SKILL.md → invocation traces → RLVR fine-tune lifecycle.
---

# Phase 10 — HeavySkill inner skill + RLVR pipeline

For hard reasoning tasks (multi-step proofs, complex algorithm design,
high-stakes experimental decisions), the largest under-exploited
test-time-scaling lever is **parallel reasoning followed by
sequential deliberation** — the HeavySkill paper (arXiv:2605.02396)
shows it lifts GPT-OSS-20B on LiveCodeBench from 69.7% to 85.5%, and
nearly doubles R1-Distill-Qwen-32B on IFEval (35.7% → 69.3%). The
paper also demonstrates that the workflow can be distilled into a
*portable Markdown skill file* and further internalised into model
weights via RLVR (≈ +10% HM@4 in the first 100 training steps on a
7B-class backbone).

P10 lands HeavySkill as a default inner skill in `polaris_skills`,
plus the SKILL.md → invocation-traces → RLVR-training-data lifecycle
that future-proofs Polaris's reasoning capability against frontier
model upgrades.

## Scope

- **HeavySkill as a built-in skill** (new
  `polaris_skills.builtin.heavy_thinking.SKILL.md`):
    - Activation conditions: complex maths/logic, code competition,
      uncertain initial approach, tasks where correctness is critical
      and verifiable.
    - Parallel reasoning protocol: spawn K independent reasoning
      agents (default K=8 for normal hard, K=16 for very hard).
    - Sequential deliberation: K^(1)=4 deliberation samples over the
      serialised memory cache.
    - Optional iterative deliberation up to N=4 (with documented
      caveat that HP@K degrades past N=2 due to cumulative noise).
    - Output constraints by domain (`\boxed{}` for maths, code blocks
      for programming, etc.).
- **Two-stage workflow runner** (new
  `polaris_skills.builtin.heavy_thinking.workflow`):
    - Pure-Python pipeline for cases where the orchestrator does not
      itself spawn subagents.
    - Memory-cache builder: prune trajectories to fit max length;
      shuffle to prevent positional bias.
    - Default config: temperature 1.0, top_p 0.95, top_k 10.
- **Cross-model invariant on the deliberator** (extension to
  `polaris_core.permissions.invariants`):
    - The K parallel thinkers may share a model family.
    - The deliberator **must** be a different family from the
      thinkers — extends the existing executor/reviewer cross-model
      invariant to test-time-scaling settings.
    - Counter-intuitive finding from the paper preserved: the
      deliberator does not need to be the strongest reasoner; it
      needs to be a strong instruction-follower.
- **Process-reward observability** (new
  `polaris_evals.process_reward`):
    - Per-trajectory M@K, P@K, V@K metrics computed inline.
    - HM@K, HP@K computed after deliberation.
    - Hierarchy validated per request: HP@K ≥ HM@K ≥ V@K ≥ M@K should
      hold; if it doesn't, log an anomaly for review.
- **RLVR training-data pipeline** (new
  `polaris_skills.training.rlvr_dataset`):
    - Convert HeavySkill traces → RLVR training tuples
      `(query, parallel trajectories, deliberation, gold verdict)`.
    - Reward function: HM@4-correct → +1, HM@4-wrong → -1.
    - Filter for query-pass-rate ∈ [0, 0.625] (where deliberation
      adds the most signal, per paper's pass-rate-distribution
      analysis).
- **GSPO trainer scaffolding** (new
  `polaris_skills.training.gspo_trainer`):
    - Group Sequence Policy Optimisation under a VeRL-equivalent
      infrastructure.
    - K=8 stable; K=16 needs careful sequence-length handling
      (matches paper's entropy-collapse observation).
    - Initial supported targets: 7B-class open-weight backbones (R1-
      Distill-Qwen-7B class).

## Out of scope

- **Distributed-cluster RLVR training**. The trainer scaffolding
  ships in P10; *running* full-scale fine-tunes is opt-in per
  programme and consumes meaningful compute budget. Initial release
  targets single-machine 7B-class fine-tunes; multi-node training is
  a future operational concern.
- **Tree-of-Thoughts / LATS integration**. Heavy thinking is
  parallel-then-aggregate. Tree search with explicit value functions
  is the territory of P18.
- **Heavy thinking on subjective tasks**. The HeavySkill paper shows
  marginal/negative gains on Arena-Hard-style preference tasks. The
  activation rules in `SKILL.md` deliberately exclude these.

## New bright lines

- **`BL-RLVR-FINETUNE-START`** — initiating an RLVR fine-tune of a
  base model is a substantial compute-and-cost commitment. Always
  HITL, even from the daemon.
- **`BL-INTERNALISED-SKILL-DEPLOY`** — replacing in-prompt SKILL.md
  invocation with an RLVR-internalised model is a model-substitution
  decision; HITL confirmation required.

## Acceptance criteria

- **LiveCodeBench HM@4 lift on a GPT-OSS-20B-class model**: ≥ 85.0%
  starting from M@K ≈ 69.7% (matches paper).
- **IFEval HM@4 lift on R1-Distill-Qwen-32B-class**: ≥ 65.0%
  starting from M@K ≈ 35.7% (paper reports 69.3%).
- **HM@4 ≥ V@K consistently** across STEM benchmarks (AIME25,
  BeyondAIME, HMMT, GPQA-Diamond) — validates the deliberation
  benefit over majority voting.
- **HP@4 sometimes exceeds P@K** — frontier-model qualitative check
  that deliberation can synthesise correct answers no parallel run
  produced.
- **Cross-model deliberator test**: same-family deliberator and
  thinkers fails our invariant check; the orchestrator falls back
  to a reviewer-family deliberator automatically.
- **RLVR sub-phase (P10.1)**: visible HM@4 lift of ≥ 5% in the first
  100 training steps on a 7B-class backbone with K=8 stable training.

## Migration from existing P0–P7

HeavySkill activates *inside* existing skills when their activation
conditions match (`research-lit` for hard literature questions,
`experiment-lifecycle` analyse stage, `respond-to-reviews` for
reviewer-comment synthesis, etc.). It does not replace skills; it
amplifies them at run-time when the lead agent declares a task as
"hard reasoning."

The existing cross-model executor/reviewer invariant extends cleanly:
when a HeavySkill invocation completes, its HM@4 output passes through
the standard reviewer (still a third family from the deliberator,
maintaining cross-family adversarial review at three layers).

## Source artefacts

- [`/docs/156-heavyskill-parallel-reasoning-deliberation.md`](../../../docs/156-heavyskill-parallel-reasoning-deliberation.md)
- Wang et al. 2026 — HeavySkill paper (arXiv:2605.02396).
- Adjacent: [`/docs/15-tree-of-thoughts-lats.md`](../../../docs/15-tree-of-thoughts-lats.md),
  [`/docs/97-qwen-prm.md`](../../../docs/97-qwen-prm.md),
  [`/docs/98-diversity-collapse-mas.md`](../../../docs/98-diversity-collapse-mas.md).
- VeRL framework (Sheng et al. 2025) — RLVR infrastructure.
- GSPO algorithm (Zheng et al. 2025) — Group Sequence Policy
  Optimisation.

## Estimated effort

~2–3 weeks for the workflow + skill file + integration. RLVR
fine-tune sub-phase **P10.1** adds another 4–8 weeks depending on
scope (single-target vs multi-target training, dataset construction
quality, evaluation rigour). Recommend shipping P10.0 (workflow +
skill) in v2.0; P10.1 (RLVR) as a v2.1 / v2.2 enhancement once the
in-context HeavySkill is operationally stable.
