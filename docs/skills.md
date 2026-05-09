---
title: Polaris — Skills (reference implementation)
description: Polaris is the reference implementation of the cross-project skill self-evolution architecture. The shared package `harness-skills` is distilled from polaris-skills.auto_creator.
---

# Polaris — Skills (reference implementation)

Polaris already implements the full skill self-evolution stack:

- `polaris-skills.auto_creator` — proposes candidate `SKILL.md` files from
  trace patterns; gated by `BL-PROMOTE-SKILL`.
- `polaris-skills.builtin/*` — 20+ shipped skills (research-lit, idea-triage,
  experiment-lifecycle, draft-preprint, …).
- v2.1 P21–P27: federated retrieval, citation-graph substrate, watch-list
  ingestion, trust tiering, cross-source triangulation, domain-aware routing,
  author/lab memory.

The shared `harness-skills` package at
[`research/harness-engineering/packages/harness-skills/`](../../../packages/harness-skills/)
distils the polaris auto-creator design into a vendoring-friendly module so
the other 13 projects can adopt the same pattern. Polaris itself does not
depend on `harness-skills` — it is the donor.

## Corner of the design space

| Axis | Value |
|---|---|
| Feedback signal | All four (dialogue, document, failure trace, HIR trace) |
| Skill artifact | Single SKILL.md + sidecar files |
| Parameter access | Frozen weights |
| Co-evolution | Auto-creator pattern + cross-source triangulation |

## Active bright-lines for skills

- `BL-PROMOTE-SKILL` — held-out eval gate + HITL approval before any
  candidate enters the active library (block 14, P10).
- `BL-EVIDENCE-RETRACTED`, `BL-EVIDENCE-T3-ONLY` — trust-gate composes
  with ClaimGate (P24).
- `BL-GRAPH-WALK-LARGE` — citation-graph walk above 5000 works requires
  HITL (P22).

## What changed in this turn

- Lifted polaris-skills auto-creator design into the shared package.
- All 469 polaris tests still green (no functional regression).
- The 6 v2.1 docs (P21–P27 + synthesis) cite this skills doc as the
  reference.

## Cross-references

- [`packages/harness-skills/`](../../../packages/harness-skills/) — the
  shared reference module other projects vendor.
- [`HARNESS_SKILLS_INTEGRATION_PLAN.md`](../../../HARNESS_SKILLS_INTEGRATION_PLAN.md)
  — the cross-project integration plan.
- [docs/167-autoskill-experience-driven-lifelong-learning.md](../../../docs/167-autoskill-experience-driven-lifelong-learning.md)
  — the dialogue-corner reference.
- [docs/171-skill-self-evolution-2026-synthesis.md](../../../docs/171-skill-self-evolution-2026-synthesis.md)
  — the design-space map.
