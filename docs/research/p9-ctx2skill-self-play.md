---
title: "Phase 9 — Ctx2Skill adversarial self-play skill construction"
description: Multi-agent self-play loop with Cross-Time Replay that constructs context-specific skills from any technical document, without human supervision or external feedback.
---

# Phase 9 — Ctx2Skill adversarial self-play skill construction

P0–P7 ships an `auto_creator` (P7) that detects repeating tool
patterns in observed traces and proposes new skills under the
`BL-PROMOTE-SKILL` gate. This works for *traces*, but not for
*static context documents* — a paper, a regulatory specification, a
technical manual whose contents the agent has never touched yet. The
Ctx2Skill paper (arXiv:2604.27660) shows that an adversarial
multi-agent self-play loop — Challenger / Reasoner / Judge with
per-side Proposer/Generator pairs — can construct portable
natural-language skill sets *from a single dense context document*,
without any external feedback signal, and that a Cross-Time Replay
mechanism reliably picks the most generalisable skill set across
iterations to prevent adversarial collapse.

P9 lands the Ctx2Skill loop as a first-class skill-construction path
in `polaris_skills`, complementing the existing trace-based
`auto_creator`. Both feed candidate skills into the same
`BL-PROMOTE-SKILL` gate.

## Scope

- **Self-play loop runtime** (new
  `polaris_skills.ctx2skill.self_play_loop`):
    - N=5 default iterations; M=5 tasks per iteration.
    - Two co-evolving skill sets: `S^R` (Reasoner) and `S^C`
      (Challenger).
    - At each iteration: Challenger generates M tasks + rubrics →
      Reasoner attempts each task → Judge produces per-rubric
      verdicts → Proposer/Generator pairs update the corresponding
      side's skill set.
- **Five frozen-LM agent roles** (each defined as a Markdown skill
  file with frontmatter):
    - **Challenger** (`polaris_skills.ctx2skill.challenger`):
      generates probing tasks + rubrics from context C, conditioned on
      its own evolving `S^C`. Tasks must require *inducing the rules
      of C* rather than paraphrasing surface spans.
    - **Reasoner** (`polaris_skills.ctx2skill.reasoner`): solves
      tasks under its current `S^R` and the raw context C.
    - **Judge** (`polaris_skills.ctx2skill.judge`): strict per-rubric
      binary verdict; **must be a different model family from the
      Reasoner** (preserves the Polaris invariant on cross-model
      adversarial pairs). Uses `S^J = ∅` (no skills) to avoid
      contaminating its evaluation.
    - **Proposer (one per side)** (`polaris_skills.ctx2skill.proposer`):
      synthesises diagnoses *across cases*, not per-case. Output:
      action (add/merge), target skill name, description,
      justification.
    - **Generator (one per side)** (`polaris_skills.ctx2skill.generator`):
      materialises diagnoses into a complete replacement skill set,
      preserving every unrelated entry verbatim.
- **Cross-Time Replay mechanism** (new
  `polaris_skills.ctx2skill.cross_time_replay`):
    - Hard probe set `Q_h`: failed task with the lowest rubric pass
      rate from each iteration.
    - Easy probe set `Q_e`: solved task with the fewest rubrics from
      each iteration.
    - Re-evaluate each candidate skill set `S^R_i` on both probes;
      compute Laplace-smoothed solving rates `ρ_h(i)`, `ρ_e(i)`.
    - Select `i* = argmax(ρ_h(i) · ρ_e(i))` — **multiplicative form
      is essential**: a skill set that resolves late failures at the
      cost of regressing on easy probes is rejected through `ρ_e`.
- **`ctx2skill_construct` user-facing skill** (new
  `polaris_skills.builtin.ctx2skill_construct.SKILL.md`):
    - Inputs: context path (paper / spec / manual), N, M.
    - Outputs: `S*^R` as a directory of `SKILL.md` files (one per
      newly-constructed skill).
    - Routes through `BL-PROMOTE-SKILL` for promotion.
- **Quality dashboard extension** (new
  `polaris_evals.skill_quality`):
    - Five-dimension judge-based scoring (faithfulness, clarity,
      coverage, conciseness, structure) — the paper's Table 2 format.
    - Held-out probe set per context to validate generalisation
      before promotion.

## Out of scope

- **Cross-context skill composition**. P9 constructs skills *per
  context*. Composing skills across multiple contexts (a meta-replay
  spanning multiple Ctx2Skill runs) is reserved for a future
  enhancement (likely P21+).
- **Reward-driven skill optimisation**. Ctx2Skill is explicitly the
  *no-external-feedback* regime. When verifiable feedback is
  available (e.g., experiment outcomes), the existing P7
  `auto_creator` path remains the right tool.
- **Skill RLVR fine-tuning**. The training-data pipeline that turns
  promoted skills into RLVR data lives in P10 (HeavySkill).

## New bright lines

- **`BL-CTX2SKILL-RUN`** — invoking the Ctx2Skill self-play loop on a
  context document is itself a side-effecting action: it consumes
  ≥ 125 LM calls (5 roles × 5 tasks × 5 iterations) and produces
  candidate `SKILL.md` files. In `auto_mode`, the daemon may invoke
  this freely under the per-program budget cap; in tighter modes,
  HITL confirmation is required.
- (Re-uses existing `BL-PROMOTE-SKILL`.)

## Acceptance criteria

- **CL-bench solving rate lift on a GPT-4.1-class backbone**: ≥ +5.4
  absolute points over the no-skills baseline (matching the published
  Ctx2Skill result).
- **Cross-Time Replay ablation**: removing CTR (using last-iteration
  skills unconditionally) costs ≥ 1.8 pp on GPT-4.1-class — validates
  that CTR is doing meaningful work, not just smoothing.
- **Generated skill quality**: average ≥ 89 across the 5-dimension
  judge (paper's Ctx2Skill scores 89.8 average; we target the same).
- **Cross-model invariant preserved**: in every Ctx2Skill run, the
  Reasoner and Judge are different model families; runs that violate
  this invariant fail loudly at construction time.
- **Skill transfer test**: skills constructed by GPT-4.1-as-Reasoner
  should give GPT-5.1-as-Reasoner a measurable lift (≥ +2 pp on
  CL-bench), demonstrating portability.
- **Promotion discipline**: every skill that passes the loop runs
  through `BL-PROMOTE-SKILL` — no auto-deployed skills, ever.

## Migration from existing P0–P7

The existing P7 `auto_creator` continues to work on observed trace
patterns; P9 complements with context-document construction. Both
funnel into the same promotion gate. Skills constructed via either
path become indistinguishable once promoted; downstream code does not
need to know which path produced a given skill.

A small extension to the skill metadata adds a `provenance:
ctx2skill` or `provenance: auto_creator` tag for observability and
later reasoning-bank-driven analysis ("which construction path
produces longer-lived skills?").

## Source artefacts

- [`/docs/154-ctx2skill-self-evolving-context-skills.md`](../../../docs/154-ctx2skill-self-evolving-context-skills.md)
- Si et al. 2026 — Ctx2Skill paper (arXiv:2604.27660v2).
- CL-bench — Si et al. 2026 (500 contexts, 1,899 tasks, 31,607 rubrics).
- Adjacent: [`/docs/04-skills.md`](../../../docs/04-skills.md),
  [`/docs/68-atomic-skills-scaling-coding-agents.md`](../../../docs/68-atomic-skills-scaling-coding-agents.md),
  [`/docs/71-karpathy-skills-single-file-guardrails.md`](../../../docs/71-karpathy-skills-single-file-guardrails.md).

## Estimated effort

~3–4 weeks. The five-role loop is ~1.5 weeks of orchestration glue;
Cross-Time Replay is ~3 days; the quality-dashboard extension to
`polaris-evals` is another ~1 week. The largest variable is
prompt-engineering iterations on the Proposer's cross-case synthesis
quality.
