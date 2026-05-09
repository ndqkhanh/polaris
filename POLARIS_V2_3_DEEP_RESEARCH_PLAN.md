# POLARIS — v2.3 Deep-Research Roadmap (Tier-1: Architecture)

> **Living-knowledge supplement to `POLARIS_V2_PLAN.md`,
> `POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`, and
> `POLARIS_V2_2_DEEP_RESEARCH_PLAN.md`.** Adds phases **P33–P36**
> covering the *architecture* tier of the May-2026 deep-research wave:
> tree-search experiment manager, Co-STORM mind-map Wiki backbone,
> TTD-DR draft-as-state writer, and the AstaBench + BrowseComp-Plus
> public-leaderboard harnesses.
>
> Read alongside [`docs/172`](../../docs/172-polaris-2026-deep-research-roadmap.md)
> (the synthesis), [`POLARIS_V2_2_DEEP_RESEARCH_PLAN.md`](POLARIS_V2_2_DEEP_RESEARCH_PLAN.md)
> (the gate-surface tier — prerequisite for v2.3), and
> [`POLARIS_V2_4_DEEP_RESEARCH_PLAN.md`](POLARIS_V2_4_DEEP_RESEARCH_PLAN.md)
> (the training-surface tier — successor to v2.3).

---

## §0 — Why this supplement

v2.2 closed Gaps 4 and 5 (heartbeat scheduling and three-gate AND).
v2.3 closes the *architecture* gaps that the synthesis at
[docs/172](../../docs/172-polaris-2026-deep-research-roadmap.md) §3
identified:

| Gap | Closed by |
|---|---|
| 2. Single-threaded, not tree-searched | **v2.3 P33** (Sakana experiment manager + branch-and-prune skill) |
| 3. Flat-markdown Wiki, not typed mind-map | **v2.3 P34** (Co-STORM mind-map graph) |
| Writer is non-iterative | **v2.3 P35** (TTD-DR draft-diffusion writer) |
| No public-leaderboard signal beyond DRB | **v2.3 P36** (AstaBench + BrowseComp-Plus harnesses) |

### Position in the May-2026 landscape

| What others ship | What Polaris v2.3 must match |
|---|---|
| Sakana AI-Scientist-v2 → Best-First MCTS over experiment-program nodes | Tree-search controller with budget-aware pruning, gated by ClaimGate at every commit point |
| Co-STORM → dynamic mind-map updated turn-by-turn during multi-perspective discourse | Typed graph backbone for the Research Wiki (claim / source / contradiction nodes; agreement / contradiction / supports / cites edges) |
| TTD-DR → diffusion-style draft as canonical state, retrieval as denoising signal | Per-patch ClaimGate fires; uncertainty-driven sub-query generation |
| Ai2 AstaBench → 11-sub-bench × 16-leaderboard with cost axis | Leaderboard-grade harness wired into `polaris-evals` |
| Waterloo BrowseComp-Plus → fixed-corpus + graded citations (ACL 2026 Main) | Citation-accuracy axis directly probes Polaris's federation strength |

### Identity — what does NOT change

The twelve v1 / v2 / v2.1 / v2.2 invariants (`POLARIS_V2_PLAN.md` §1 +
`POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md` §0 +
`POLARIS_V2_2_DEEP_RESEARCH_PLAN.md` §0) carry forward verbatim. v2.3
adds two more, scoped to architecture:

13. **Branch commits pass the three-gate AND.** A tree-search node
    cannot commit a child claim into the program graph without passing
    ClaimGate × AttributionAlignmentGate × TriangulationGate. Failed
    branches are pruned, not committed-then-rolled-back.
14. **Wiki edits are typed graph operations.** The Research Wiki is a
    mind-map graph (`WikiGraph`) of typed nodes and typed edges; flat
    markdown is a *render*, not the canonical state. Every edit is a
    typed `add_node` / `add_edge` operation persisted as JSONL.

---

## §1 — Architecture

```mermaid
flowchart TB
    Loop["Agent loop (block 01)"]

    subgraph Tree["Tree-search experiment manager (P33)"]
        Mgr["ExperimentManager<br/>(branch-and-prune controller)"]
        Branch["Branch nodes<br/>(num_workers, steps)"]
        Prune["Prune policy<br/>(failed verifier → drop branch)"]
    end

    subgraph Wiki["Mind-map Wiki backbone (P34)"]
        Graph["WikiGraph<br/>typed nodes + edges"]
        Render["render_to_markdown()<br/>(flat-md is a view)"]
    end

    subgraph Writer["TTD-DR draft-diffusion writer (P35)"]
        Draft["Draft (canonical state)"]
        Patch["patch_loop:<br/>uncertainty → sub-query → patch"]
        PerPatchGate["ClaimGate × Attribution × Triangulation<br/>per patch"]
    end

    subgraph Bench["Bench harnesses (P36)"]
        Asta["asta_bench/<br/>(Ai2)"]
        BCP["browsecomp_plus/<br/>(Waterloo)"]
    end

    Loop --> Mgr
    Mgr --> Branch
    Mgr --> Prune
    Mgr -->|commit| Loop

    Loop --> Graph
    Graph --> Render
    Render -.read-only.-> Loop

    Loop --> Draft
    Draft --> Patch
    Patch --> PerPatchGate
    PerPatchGate --> Draft

    Loop -.nightly.-> Asta
    Loop -.nightly.-> BCP

    classDef new fill:#ffe0b2,stroke:#e65100,stroke-width:2px
    class Tree,Wiki,Writer,Bench new
    class Loop existing
```

### Package map (deltas vs v2.2)

| Package | Status |
|---|---|
| `polaris-skills` | **Extended (P33 + P35)** — new `research/branch_and_prune.py` skill + `writing/draft_diffusion.py` skill |
| `polaris-domains` | **Extended (P33)** — `ml/experiment_manager.py` |
| `polaris-core/memory` | **Extended (P34)** — `wiki_graph.py` typed graph alongside existing `wiki/store.py` |
| `polaris-evals/benchmarks` | **Extended (P36)** — new `asta_bench/` and `browsecomp_plus/` packages |

---

## §2 — Phases P33 through P36

### P33 — Tree-search experiment manager (Sakana-style)

**Why now.** Polaris's daemon loop is essentially linear. Sakana
AI-Scientist-v2's `bfts_config.yaml` (num_workers, steps, debug-retry
per failing node) plus Tongyi's IterResearch "Heavy" mode (parallel
rollouts + selection) show that branching the executor and pruning
failing branches beats a single loop. Tree-search is a *commit
discipline*: every node either passes the three-gate AND or is pruned.

**Source artefacts.** [AI Scientist v2 (arXiv 2504.08066)](https://arxiv.org/abs/2504.08066);
[Sakana AI-Scientist-v2 repo](https://github.com/SakanaAI/AI-Scientist-v2).

**Concrete deliverables.**

```text
packages/polaris-skills/src/polaris_skills/research/
  __init__.py                # NEW
  branch_and_prune.py        # NEW — TreeNode + best-first MCTS controller
                             # config: num_workers, max_steps, debug_retry
                             # commit gate: gate_chain(claim, evidence)

packages/polaris-domains/src/polaris_domains/ml/
  experiment_manager.py      # NEW — ExperimentManager wraps the controller
                             # for the ML domain shell; budget-bounded
```

**Bright-line gates added.**

```
BL-TREE-COMMIT          A tree-search branch cannot commit into the
                        program graph until the three-gate AND
                        accepts every claim on the branch's path.
BL-TREE-COST            Tree expansion respects the program's cost
                        envelope; expansion past BL-SPEND-OVER is
                        queued, not run.
```

**Success criteria.**

- A 4-branch tree expansion completes within budget on a synthetic
  program; failed branches are pruned, not committed.
- Default tree-search controller's commits all pass the v2.2 three-gate
  AND.
- Existing 562 polaris tests still pass.

**Effort.** ~2 weeks.

---

### P34 — Co-STORM mind-map Wiki backbone

**Why now.** Polaris's Research Wiki today is unstructured Markdown.
Co-STORM's `co_storm_agents.py:DynamicMindMap` is updated turn-by-turn
during multi-perspective discourse, with explicit Moderator + Expert
agent roles. Porting this gives Polaris a *typed graph* Wiki backbone
where every claim, source, and contradiction has a typed node — and
where `polaris-graph` (citation graph substrate) and `polaris-core/memory`
finally share a schema.

**Source artefacts.** [stanford-oval/storm](https://github.com/stanford-oval/storm)
(Co-STORM module: `knowledge_storm/collaborative_storm/`).

**Concrete deliverables.**

```text
packages/polaris-core/src/polaris_core/memory/
  wiki_graph.py              # NEW — WikiGraph: typed nodes + edges
                             # Node kinds: claim, source, contradiction,
                             #             question, finding
                             # Edge kinds: supports, cites, contradicts,
                             #             clarifies, derived_from
                             # Persisted as nodes.jsonl + edges.jsonl
```

**Bright-line gates added.**

```
BL-WIKI-GRAPH-LEAK    Eval-purpose nodes (purpose="eval") cannot edge
                      to research-purpose nodes; preserves the
                      BL-EVAL-LEAK isolation in the typed graph.
```

**Success criteria.**

- Round-trip: write 50 nodes + 100 edges → reload → identical graph.
- Render-to-markdown produces a stable outline matching the existing
  Wiki semantics for callers that only need the flat view.

**Effort.** ~1.5 weeks.

---

### P35 — TTD-DR draft-diffusion writer

**Why now.** Polaris's writer (`polaris-skills/writing/`) treats the
draft as a *scratchpad* and finalises in a single pass. TTD-DR
(arXiv:2507.16075) treats the draft as the *canonical state* and
performs a denoising loop: identify what's still uncertain in the
draft → generate sub-queries → RAG-synthesize answers → patch the
draft. ClaimGate fires per-patch instead of only at finalize.

**Source artefacts.** [TTD-DR (arXiv 2507.16075)](https://arxiv.org/abs/2507.16075).

**Concrete deliverables.**

```text
packages/polaris-skills/src/polaris_skills/writing/
  draft_diffusion.py         # NEW — DraftDiffusion writer
                             # state: current_draft (markdown)
                             # operators: identify_uncertainty / patch
                             # per-patch hook: gate_chain
```

**Bright-line gates added.**

```
BL-DRAFT-PATCH-GATE   Every patch passes the three-gate AND before it
                      is applied to the canonical draft. Rejected
                      patches are dropped; the draft is never silently
                      mutated.
```

**Success criteria.**

- A planted-uncertainty draft converges in ≤ 10 patches when supplied
  with matching evidence; refuses convergence when evidence is absent.
- Per-patch ClaimGate trips visible in HIR events.

**Effort.** ~1.5 weeks.

---

### P36 — AstaBench + BrowseComp-Plus harnesses

**Why now.** Per docs/172 §4, the only public 2025-2026 venues that
score Polaris's distinctive surface are AstaBench, DeepResearch Bench,
and BrowseComp-Plus. P31 shipped DRB; P36 closes the triple.

**Source artefacts.** [AstaBench (Ai2)](https://allenai.org/asta/bench);
[BrowseComp-Plus (arXiv 2508.06600, ACL 2026 Main)](https://arxiv.org/abs/2508.06600).

**Concrete deliverables.**

```text
packages/polaris-evals/src/polaris_evals/benchmarks/
  asta_bench/
    __init__.py
    tasks.py               # 11 sub-benchmarks; load + filter by sub-id
    cost_metric.py         # Asta's cost-axis (track time + USD)
    runner.py              # run_asta_bench(daemon, sub_bench_id)
    harness.py
  browsecomp_plus/
    __init__.py
    tasks.py               # 830-Q fixed corpus loader
    citation_grader.py     # graded citation-accuracy scorer
    runner.py              # run_browsecomp_plus(daemon)
    harness.py
```

**Bright-line gates added.** None new (`BL-EVAL-LEAK` from P31 covers
both).

**Success criteria.**

- Both harnesses run on hermetic fixtures without network access.
- Cost-axis tracking on AstaBench is reproducible.
- Citation grading on BrowseComp-Plus accepts only Polaris-emitted
  citations that resolve to a valid Evidence row.

**Effort.** ~2 weeks (both together).

---

## §3 — Cross-cutting invariants (added by v2.3)

13. **Branch commits pass the three-gate AND.** Tree-search nodes
    pass ClaimGate × AttributionAlignmentGate × TriangulationGate
    before commit. Failed branches are pruned.
14. **Wiki edits are typed graph operations.** The Wiki is a typed
    `WikiGraph`; flat markdown is a render, not the canonical state.

---

## §4 — Sequencing

| Wave | Phases | Effort |
|---|---|---|
| **W0** | P33 Tree-search experiment manager | ~2 weeks |
| **W0** | P34 Co-STORM mind-map Wiki | ~1.5 weeks |
| **W1** | P35 TTD-DR draft-diffusion writer | ~1.5 weeks |
| **W1** | P36 AstaBench + BrowseComp-Plus | ~2 weeks |

Total: **~7 weeks of person-time** for the v2.3 surface. W0 phases
ship in parallel; W1 depends on the v2.2 three-gate AND being stable
(which it is).

---

## §5 — Deferred to v2.4

| Lift | Plan |
|---|---|
| Tongyi IterResearch "Heavy" mode | v2.4 P37 |
| smolagents CodeAgent dispatch | v2.4 P38 |
| Search-R1 / GRPO RL recipe (Gap 1) | v2.4 P39 |
| AgentPRM / HiPRAG rubrics | v2.4 P40 |
| Biomni datalake + Know-How template | v2.4 P41 |

---

## §6 — Success criteria for v2.3 as a whole

- ✅ Tree-search controller commits pass the v2.2 three-gate AND on
  100% of a planted suite.
- ✅ WikiGraph round-trips and renders to markdown matching existing
  Wiki semantics.
- ✅ Draft-diffusion writer converges on planted-uncertainty fixtures.
- ✅ AstaBench + BrowseComp-Plus harnesses run on hermetic fixtures.
- ✅ All 562 existing polaris tests still pass.
