---
title: "Phase 18 — Tree-search inner skills (ToT / LATS) for hardest reasoning"
description: Add Tree-of-Thoughts and Language-Agent-Tree-Search inner skills with process-reward modelling, activated only on the hardest reasoning tasks where HeavySkill alone hits a ceiling.
---

# Phase 18 — Tree-search inner skills

P10 (HeavySkill) covers parallel-then-deliberate as the default inner
reasoning skill. For the very hardest reasoning tasks — multi-step
mathematical proofs, complex algorithm design with explicit
exploration, theorem-prover sketch generation — the right primitive
is *search over a tree of thought trajectories with explicit value
functions*, as introduced by Tree of Thoughts ([15](../../../docs/15-tree-of-thoughts-lats.md))
and refined by Language Agent Tree Search (LATS).

P18 adds these as advanced inner skills, activated only when:
*(a)* the task is in math / physics / algorithm-design domain shells,
*(b)* HeavySkill (P10) HM@4 has run and HP@4 substantially exceeds
P@K (signalling that deeper search would help), and *(c)* the active
programme has explicitly enabled `inner_skills.tree_search_enabled:
true`. Process-reward modelling (Qwen-PRM-style at
[97](../../../docs/97-qwen-prm.md)) provides the value function.

## Scope

- **Tree-of-Thoughts BFS / DFS variants** (new
  `polaris_skills.builtin.tree_search_thinking`):
    - `bfs.py` — BFS over the thought tree with value-function
      pruning at each level. Default beam width = 4.
    - `dfs.py` — DFS variant. Default depth budget = 5; backtrack
      when value drops below threshold.
    - `lats.py` — Language Agent Tree Search (Yao et al.)
      integrating value function + reflection loops; closer to MCTS
      than pure ToT.
- **Process-reward model** (new
  `polaris_skills.builtin.tree_search_thinking.process_reward`):
    - Qwen-PRM-style step-level reward: scores each intermediate
      reasoning step on a 0–1 scale.
    - Pre-trained model loaded from a weights file; training is a
      separate concern (tracked by P10's RLVR pipeline).
    - The PRM serves as the value function in BFS / DFS / LATS.
- **`tree_search_thinking` SKILL.md**:
    - Activation conditions: math / physics / algorithm-design tasks
      AND HeavySkill HP@4 > P@K + threshold AND programme has
      enabled tree-search.
    - Cost discipline: `tree_search_max_nodes` cap (default 256);
      per-search budget tracked against `BL-COST-CIELING`.
    - Falls back to HeavySkill (no tree expansion) when value
      function indicates uniform scores across alternatives (signal
      that deeper search won't help).
- **`proof_assistant` skill** (new
  `polaris_skills.builtin.proof_assistant`):
    - Domain-specialised for the math shell only.
    - Workflow: generate proof sketch → search elaborations of each
      sketch step under PRM-guided BFS → verify final proof.
    - `ProofImportClosureGate` (existing math-shell ethics gate)
      preserved end-to-end.
    - Optional integration with Lean / Coq / Isabelle proof
      assistants (out of scope for P18.0; reserved for P18.1
      sub-phase if the math shell warrants it).

## Out of scope

- **Tree search for non-math/physics/algorithm tasks**. The cost is
  rarely justified; HeavySkill suffices.
- **Training the PRM from scratch**. P18 ships with a pre-trained
  PRM. Training a new PRM (on Polaris's own programme history) is
  reserved for a future research enhancement.
- **Distributed tree search across multiple machines**. Single-
  machine tree search is the v2 target; distributed search is a
  v2.x scaling concern.

## New bright lines

- **`BL-TREE-SEARCH-EXPLOSION`** — a tree search that exceeds the
  configured `tree_search_max_nodes` cap and would otherwise
  continue is a circuit-breaker bright line. The search returns
  the best partial result and escalates.
- **`BL-PROOF-ASSISTANT-AUTO-IMPORT`** — auto-importing external
  Lean / Coq / Isabelle libraries during proof search is a bright-
  line action (these libraries can carry assumptions and axioms
  that affect proof validity). HITL approval required.

## Acceptance criteria

- **MiniF2F (mathematical theorem proving) lift**: ≥ +5 pp over
  HeavySkill alone on a held-out subset.
- **MATH (hard subset) lift**: ≥ +3 pp over HeavySkill alone.
- **Search-budget bounded**: every tree search respects
  `tree_search_max_nodes` (default 256); failure-injection test
  (deliberately set max_nodes=8) confirms early termination is
  graceful.
- **Reduces to HeavySkill** when PRM scores are uniform (within 5%
  of each other across all child nodes), validated on a subset of
  benchmark queries.
- **PRM correctness check**: PRM scores correlate with ground-truth
  step correctness (manually labelled subset, n=100) at Spearman
  ≥ 0.6.

## Migration from existing P0–P7

Tree search is a new inner skill, additive to existing skills. No
existing skill is modified. The math shell (P6) gains the
`proof_assistant` skill as an optional capability.

The activation discipline is conservative: tree search is *opt-in
per programme* via `polaris.yaml` setting. Most programmes will not
enable it; those that do (research programmes in math / physics /
algorithm-design) will see meaningful lift on the hardest tasks at
proportionally higher cost.

## Source artefacts

- [`/docs/15-tree-of-thoughts-lats.md`](../../../docs/15-tree-of-thoughts-lats.md)
- [`/docs/97-qwen-prm.md`](../../../docs/97-qwen-prm.md)
- Yao et al. 2023. *Tree of Thoughts*. NeurIPS 2023.
- LATS: Zhou et al. 2024. *Language Agent Tree Search*.
- Adjacent reasoning chapters:
  [`/docs/16-plan-and-solve.md`](../../../docs/16-plan-and-solve.md),
  [`/docs/17-rewoo.md`](../../../docs/17-rewoo.md),
  [`/docs/32-recurrent-depth-implicit-reasoning.md`](../../../docs/32-recurrent-depth-implicit-reasoning.md),
  [`/docs/51-rebalance-efficient-reasoning.md`](../../../docs/51-rebalance-efficient-reasoning.md),
  [`/docs/84-swe-search-mcts.md`](../../../docs/84-swe-search-mcts.md),
  [`/docs/156-heavyskill-parallel-reasoning-deliberation.md`](../../../docs/156-heavyskill-parallel-reasoning-deliberation.md).

## Estimated effort

~2–3 weeks. BFS / DFS / LATS implementations are ~1 week; PRM
integration is ~3 days; proof_assistant skill is ~1 week (excluding
optional theorem-prover integration which is reserved). Activation-
discipline integration is ~2 days.
