---
title: "Phase 17 — Memento case-bank with soft-Q retrieval"
description: Add a Memento-style M-MDP case bank — final-step (s_T, a_T, r_T) tuples with soft-Q retrieval, cognitive-weight-driven reward thresholding, and dual-encoder retrieval training.
---

# Phase 17 — Memento case-bank with soft-Q retrieval

The existing ReasoningBank (P1) stores high-level patterns and
strategies — useful but qualitative. Memento (arXiv:2508.16153,
covered at [106–109](../../../docs/106-memento-paper-theory.md))
provides a stronger formalism: a Memory-augmented MDP (M-MDP) whose
state is augmented with an episodic case bank, where *policy
improvement* is rewriting memory and *policy evaluation* is retrieval
under a soft-Q-greedy policy. This sits naturally underneath
ReasoningBank as a *quantitative substrate*: ReasoningBank captures
the "what worked / what didn't" patterns; the case bank stores the
final-step tuples that ground those patterns in concrete outcomes.

P17 adds the case bank, soft-Q retrieval, reward-thresholded writes,
and dual-encoder retriever training. The cognitive-weight schema
introduced in P8 (MEMTIER) is shared: the same `cognitive_weight ∈
[-1, 1]` updated by the attribution loop also drives reward-
thresholded case-bank writes.

## Scope

- **Case bank store** (new `polaris_core.memory.case_bank`):
    - On-disk JSONL of final-step tuples `(s_T, a_T, r_T)` per
      episode.
    - `s_T` = serialised final state (query, retrieved cases,
      trajectory history); `a_T` = final tool action / answer; `r_T`
      = terminal reward (binary or graded).
    - Append-only; project-scoped; agent-private by default
      (extends MEMTIER's multi-agent isolation pattern).
- **Soft-Q retriever** (new
  `polaris_core.memory.case_bank.retriever`):
    - **Non-parametric variant** (default at deployment time):
      embedding similarity (dense) over case `q` field; softmax-
      ranked by Q̂(q, c) with temperature α.
    - **Parametric variant** (after retraining): dual-encoder
      trained contrastively on accumulated positives / negatives.
    - K=4 retrieval window (matches Memento's empirical sweet spot
      from §3.4 of the paper).
    - Top-K cases injected into the planner prompt at
      `before_prompt_build` (separate from MEMTIER's two-stage
      retrieval — case bank is for *strategy guidance*, MEMTIER is
      for *factual recall*).
- **Reward-thresholded memory writer** (new
  `polaris_core.memory.case_bank.writer`):
    - Only successful (or sufficiently high-reward) trajectories
      enter the bank by default.
    - Configurable subset of failed cases retained as **hard
      negatives** for retriever training (paper's recommendation).
    - The reward is the same `cognitive_weight` field updated by
      P8's attribution loop — single shared schema.
- **Retriever trainer** (new
  `polaris_core.memory.case_bank.trainer`):
    - Periodically (default: weekly) re-train the parametric dual-
      encoder on the accumulated `(query, positive case, negative
      case)` triplets.
    - Uses contrastive loss; small dual-encoder model (~125M
      params); training fits on a single consumer GPU.
    - Trained model becomes the new retriever; non-parametric
      fallback remains available for cold-start and rollback.
- **Memory hierarchy clarification** (documentation):
    - Documented in `docs/blocks/<n>-memory-hierarchy.md`:
      ```
      1. Episodic JSONL  ........... per-day events (P8 MEMTIER)
      2. Semantic facts ............ project-shared, distilled (P8 MEMTIER)
      3. Procedural skills ......... markdown SKILL.md library (P0–P7)
      4. Case bank ................. final-step tuples for soft-Q retrieval (P17)
      5. ReasoningBank ............. high-level patterns / strategies (P0–P7)
      6. Program graph ............. typed entity index (P0–P7)
      7. Provenance ledger ......... immutable claim audit (P0–P7)
      8. Reproducibility manifests . per-artefact recipe hashes (P0–P7)
      ```
    - Each layer has a clear role; the case bank sits between
      *raw episodes* and *patterns* — it's where successful episodes
      are *consolidated for retrieval*, not just summarised.
- **Soft-Q-greedy planner integration** (extends
  `polaris_core.orchestration`):
    - The planner agent receives top-K retrieved cases at prompt-
      build time, alongside MEMTIER-retrieved facts.
    - The planner's prompt explicitly notes: "these are *historical
      cases that succeeded on similar queries*; treat them as
      strategy hints, not as ground truth."

## Out of scope

- **Replacing ReasoningBank**. ReasoningBank captures *human-readable
  patterns*; the case bank captures *machine-retrievable tuples*.
  Both coexist.
- **Online RL of the planner**. Memento's framework treats memory
  rewriting as policy improvement; we implement that. Going further
  to online RL of the planner *itself* (gradient updates of the
  planner LLM) is out of scope; deferred to a future research
  project.
- **MCTS over the case bank**. The deep-research instantiation of
  Memento uses two-stage planner-executor; we adopt that.

## New bright lines

- **`BL-CASE-BANK-WIPE`** — destructive operations on the case
  bank, like the MEMTIER stores, require explicit confirmation. The
  case bank may contain learned strategy that is irreplaceable.
- **`BL-RETRIEVER-MODEL-DEPLOY`** — deploying a re-trained dual-
  encoder retriever is a substantive change to the agent's policy.
  HITL confirmation required before swapping the active retriever.

## Acceptance criteria

- **GAIA validation Pass@3 top-1**: ≥ 87% (Memento paper's deep-
  research baseline).
- **DeepResearcher F1**: ≥ 66.6 (paper's published value).
- **Out-of-distribution lift**: +4.7 pp absolute over no-case-bank
  baseline on a held-out OOD test set (paper's published OOD
  benefit).
- **K=4 confirmed as optimum** on the held-out validation set; K=2
  and K=8 measurably worse.
- **Hard-negative retention works**: retriever trained on positives-
  only vs positives-plus-hard-negatives shows the latter has higher
  precision @ K=4 by ≥ 3 points.
- **Schema consistency with P8 cognitive weight**: a single
  `cognitive_weight` field is shared between MEMTIER episodic
  entries and case-bank entries; the attribution loop updates both
  in a single pass.

## Migration from existing P0–P7

The case bank lives below ReasoningBank in the hierarchy. Existing
ReasoningBank entries continue to be written and retrieved. P17
adds *case bank writes* at episode termination *in addition to*
ReasoningBank pattern extraction. Retrieval at planner-build time
queries both:

```
plan_inputs = {
    "memtier_facts":      stage_2_retrieval(query, k=4),     # P8
    "case_bank_cases":    soft_q_retrieve(query, k=4),       # P17
    "reasoning_patterns": reasoning_bank_lookup(query),       # P0–P7
    "program_graph_neighbours": program_graph_lookup(query),  # P0–P7
}
```

The planner prompt is structured to reference each source
distinctly so the LLM knows which is *fact*, which is *strategy
hint*, which is *high-level pattern*.

## Source artefacts

- [`/docs/106-memento-paper-theory.md`](../../../docs/106-memento-paper-theory.md)
- [`/docs/107-memento-cbr-memory.md`](../../../docs/107-memento-cbr-memory.md)
- [`/docs/108-memento-codebase-mcp.md`](../../../docs/108-memento-codebase-mcp.md)
- [`/docs/109-memento-results-and-harness.md`](../../../docs/109-memento-results-and-harness.md)
- Zhou et al. 2025. *Memento: Fine-tuning LLM Agents without Fine-tuning LLMs*
  (arXiv:2508.16153v2).
- Adjacent: [`/docs/81-reasoningbank.md`](../../../docs/81-reasoningbank.md),
  [`/docs/79-skill-rag.md`](../../../docs/79-skill-rag.md),
  [`/docs/151-memtier-why-flat-memory-breaks-at-72-hours.md`](../../../docs/151-memtier-why-flat-memory-breaks-at-72-hours.md).

## Estimated effort

~3–4 weeks. Case bank store + non-parametric retriever is ~1 week.
Reward-thresholded writer + hard-negative retention is ~3 days.
Dual-encoder trainer is ~1.5 weeks. Planner prompt integration and
multi-source retrieval coordination is ~3 days. Schema unification
with P8 cognitive weight is ~2 days.
