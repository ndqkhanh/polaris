---
title: "Block 10: Skill auto-creator"
description: Observes outcome logs in the ReasoningBank, proposes new SKILL.md files, ships ones that beat the existing skill on a held-out eval.
---

# 10 · Skill auto-creator

## What it is

A background process that:

1. Reads clustered lessons from the [ReasoningBank](05-reasoning-bank.md).
2. Proposes new skills (or new versions of existing skills) as candidate
   SKILL.md files.
3. Runs the candidate in **shadow mode** alongside the current skill on
   the held-out eval corpus.
4. If the candidate strictly beats the current skill on the rubric, opens
   a PR-shaped artifact for human approval — never auto-merges.

## Why it exists

So Polaris's capability set grows from its own outcome logs, not from
operator effort. So self-evolution is bounded by an eval gate plus a
human approval, not unsupervised drift.

## Invariants enforced

- Auto-created skills are quarantined under `skills/_auto/` until a
  human approves them.
- A candidate must strictly beat the incumbent on the eval rubric — ties
  are rejected (no churn).
- Shipping an auto-created skill triggers `SkillAutoCreator.shipped` HIR
  for audit.

## Relation to other blocks

- Reads from: [05 (ReasoningBank)](05-reasoning-bank.md), [20 (eval harness)](20-eval-harness.md).
- Writes to: [09 (skill engine)](09-skill-engine.md) on approval.

## Phase status

- **Phase 7**: ships the auto-creator. Earlier phases collect the lessons
  that will eventually train it.
