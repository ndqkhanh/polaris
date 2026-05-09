---
name: "idea-triage"
description: "Adversarial triage of a research idea — novelty, feasibility, prior-art conflicts."
version: "0.1.0"
when_to_use: "Before opening a program: spend a small budget on a structured argument *against* the idea before committing weeks of work."
requires_evidence: true
tools_module: "tools"
bright_lines: []
---

# idea-triage

Spend ≤ \$1 of compute attacking a candidate idea, then decide
**kill** vs **keep** vs **defer**. The reviewer is *required* —
self-review is rejected by the cross-model invariant.

Steps:

1. `register_idea(idea_id, statement, motivation)` records the
   candidate idea as an `Idea` graph node.
2. `score_novelty(score, rationale, prior_art_keys)` rates novelty in
   ``[0, 100]`` and lists overlapping prior work.
3. `score_feasibility(score, rationale, blockers)` rates feasibility.
4. `score_impact(score, rationale)` rates prospective impact if true.
5. `decide_triage(decision, rationale)` writes a triage page to the
   wiki and updates the idea node with the verdict
   (`kill` | `keep` | `defer`).

The reviewer model audits the final decision against the per-axis
scores; ClaimGate refuses any "supported" verdict that lacks evidence.
