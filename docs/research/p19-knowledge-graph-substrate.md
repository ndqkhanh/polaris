---
title: "Phase 19 — Knowledge-graph substrate for cross-program memory"
description: Cross-program typed entity graph with hybrid retrieval (BM25 + dense + KG traversal) that surfaces papers / authors / methods / experiments shared across programmes Polaris has run.
---

# Phase 19 — Knowledge-graph substrate

The existing program graph (P1) is per-program. As Polaris
accumulates research programmes over months and years, *cross-program
knowledge* becomes valuable: "who else has worked on this technique
in another programme?", "what papers cite an assumption that turned
out wrong?", "is this experiment a duplicate of one we ran on a
different programme six months ago?". A typed knowledge graph
([128](../../../docs/128-knowledge-graphs-as-substrate.md),
[129](../../../docs/129-kg-rag-hybrid-retrieval.md)) is the right
substrate for these queries.

P19 lands a knowledge graph that spans all programmes Polaris has
worked on, with hybrid retrieval (BM25 + dense + KG traversal) that
augments the per-program MEMTIER retrieval (P8) with cross-program
context. SQLite is the initial backing store
([130](../../../docs/130-distributed-sql-as-agent-memory.md)),
upgradable to Neo4j or Memgraph at scale.

## Scope

- **Knowledge graph store** (new `polaris_core.memory.knowledge_graph`):
    - Typed entity graph with the following entity types:
      `Paper`, `Idea`, `Experiment`, `Claim`, `Researcher`, `Method`,
      `Dataset`, `Tool`, `Benchmark`, `Program`.
    - Typed relations:
      `cites`, `builds_on`, `contradicts`, `authored_by`,
      `used_dataset`, `applied_method`, `produced_claim`,
      `was_program_step`, `tested_on_benchmark`, `extends_tool`.
    - Storage: SQLite first (file-based, durable, easy to back up).
    - Pluggable backend: same API can swap to Neo4j or Memgraph at
      scale.
- **Entity / relation extractor** (new
  `polaris_core.memory.knowledge_graph.kg_extractor`):
    - Runs as part of the consolidation daemon (P8).
    - LLM-based extraction from episodic + semantic tier:
      identifies named entities, infers relations, populates the KG
      with origin tags.
    - Heuristic fallback: pattern-based extraction (looks for
      "X cites Y", "X uses Y", "X by Z", etc.) for offline mode.
- **Hybrid retrieval** (new
  `polaris_core.memory.knowledge_graph.kg_retrieval`):
    - When retrieving "papers relevant to X":
        - BM25 / dense over per-program semantic facts (from P8).
        - KG traversal: starting from query-relevant entities,
          surface 2-hop neighbours (papers sharing authors, papers
          citing same methods, papers contradicting known claims).
        - Reranking: combined score weighted toward KG-traversal
          results when they confirm or contradict surface matches.
- **Cross-program duplicate detection** (new
  `polaris_core.memory.knowledge_graph.duplicates`):
    - When a new experiment is proposed, check the KG for similar
      historical experiments (same hypothesis, same dataset, same
      method).
    - Surface to the user as: "this is similar to programme
      `<slug>` from `<date>`; result was `<outcome>`."
- **Provenance integration** (extends existing Provenance Ledger):
    - Every KG entity / relation carries provenance: which
      programme introduced it, which session, which claim it
      supports.
    - Enables retracting a relation when its source claim is
      retracted (existing `BL-RETRACTION` propagates to the KG).

## Out of scope

- **Real-time graph updates during a single agent loop**. KG writes
  are async (during the consolidation daemon); not in the hot path
  of `before_prompt_build`.
- **Distributed KG across multiple Polaris instances**. Initial
  release is per-Polaris-installation. Cross-installation KG sharing
  is a future operational enhancement.
- **Graph-neural-network embeddings over the KG**. SQLite + 2-hop
  traversal + dense embeddings is sufficient at the scale of one
  user's programmes. GNN-based reasoning over the KG is reserved.

## New bright lines

- **`BL-KG-RELATION-FORCE`** — manually adding a KG relation that
  is not derivable from current evidence is a bright-line action.
  These manually-added relations carry a `manually_asserted: true`
  tag and are visually distinguished in the KG viewer.
- **`BL-KG-PURGE`** — destructive operations on the KG (drop tables,
  delete entities, prune entire subgraphs) require explicit
  confirmation.

## Acceptance criteria

- **KG covers all programmes**: ≥ 100% of Provenance Ledger claims
  have at least one corresponding KG entity (validated by audit).
- **Hybrid retrieval lift on multi-session synthesis**: AgentRun-72
  multi-session-synthesis score lifts ≥ 10pp vs P8 BM25-only
  (closing the gap that the MEMTIER paper documented at 0.180).
- **Cross-program duplicate detection**: catch ≥ 95% of "this
  experiment is a duplicate of one from 6 months ago" cases on a
  curated 50-case test set.
- **KG growth is bounded**: KG size grows roughly linearly with
  programme count; no quadratic explosion. Validated by stress test
  with 100 simulated programmes.
- **Retraction propagation**: when a claim is retracted via
  `BL-RETRACTION`, its supporting KG relations are flagged as
  retracted within one consolidation cycle.

## Migration from existing P0–P7

The existing program graph (P1) is per-program; P19's KG is
cross-program. The two coexist. Each programme continues to
maintain its own program graph as its primary scratchpad; the
consolidation daemon promotes selected entities to the cross-program
KG with origin tags.

The hybrid retrieval at planner-build time queries multiple sources
in priority order:

```
plan_inputs = {
    "memtier_facts":        stage_2_retrieval(query, k=4),         # P8
    "case_bank_cases":      soft_q_retrieve(query, k=4),           # P17
    "kg_neighbours":        kg_2_hop_traversal(query, k=4),         # P19
    "reasoning_patterns":   reasoning_bank_lookup(query),           # P0–P7
    "program_graph_local":  program_graph_lookup(query),            # P0–P7
}
```

The planner prompt distinguishes each source so the LLM understands
"this came from this programme's graph", "this came from the
cross-program KG", etc.

## Source artefacts

- [`/docs/128-knowledge-graphs-as-substrate.md`](../../../docs/128-knowledge-graphs-as-substrate.md)
- [`/docs/129-kg-rag-hybrid-retrieval.md`](../../../docs/129-kg-rag-hybrid-retrieval.md)
- [`/docs/130-distributed-sql-as-agent-memory.md`](../../../docs/130-distributed-sql-as-agent-memory.md)
- [`/docs/131-temporal-bitemporal-tables.md`](../../../docs/131-temporal-bitemporal-tables.md)
- [`/docs/132-vector-cdc-pipelines.md`](../../../docs/132-vector-cdc-pipelines.md)
- Adjacent: [`/docs/153-memtier-llm-distillation-and-the-three-invariants.md`](../../../docs/153-memtier-llm-distillation-and-the-three-invariants.md)
  (the BM25 ceiling that hybrid retrieval helps surpass).

## Estimated effort

~4–5 weeks. KG schema design + SQLite implementation is ~1 week.
Entity / relation extractor (LLM-based + heuristic fallback) is
~1.5 weeks. Hybrid retrieval logic is ~1 week. Cross-program
duplicate detection is ~3 days. Provenance integration is ~3 days.
KG viewer UI (web) lives in P14 surfaces — referenced here, not
built.
