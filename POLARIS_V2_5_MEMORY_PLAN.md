# POLARIS — v2.5 Memory Roadmap (Tier-3: Retrieval Architecture)

> **Living-knowledge supplement to `POLARIS_V2_PLAN.md`,
> `POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`,
> `POLARIS_V2_2_DEEP_RESEARCH_PLAN.md`,
> `POLARIS_V2_3_DEEP_RESEARCH_PLAN.md`, and
> `POLARIS_V2_4_DEEP_RESEARCH_PLAN.md`.** Adds phases **P42–P44**
> covering the *memory tier* — the highest-leverage retrieval upgrade
> per [docs/184 §5](../../docs/184-strongest-memory-techniques-synthesis-may-2026.md):
> Personalized PageRank fusion over the Program Graph, temporal
> validity on every claim, and memory-as-agent-tool-call.

---

## §0 — Why this supplement

[docs/184](../../docs/184-strongest-memory-techniques-synthesis-may-2026.md)
identifies **the single biggest unrealised lever** in Polaris's stack:

> *"PPR fusion over the existing Program Graph is the highest-leverage
> memory upgrade either harness can ship."*

The HippoRAG 2 paper ([arXiv:2502.14802](https://arxiv.org/abs/2502.14802),
ICML 2025) sweeps NaturalQA + 2WikiMultiHop + MuSiQue + NarrativeQA +
HotpotQA simultaneously by combining knowledge-graph construction +
dense embedding + Personalized PageRank ranking. Polaris already has
the substrate (Program Graph + Provenance Ledger). The gap is the
**retrieval algorithm + temporal validity + memory-as-tool-call**.

### Position in the May-2026 landscape

| What others ship | What Polaris v2.5 must match |
|---|---|
| HippoRAG 2 → PPR over entity graph + dense fusion | PPR retrieval over Program Graph claim/paper/evidence nodes |
| Graphiti / Zep → `valid_at` / `invalid_at` temporal facts | Every claim row carries temporal validity; composes with RED-RETRACTED |
| Letta → memory ops as agent tool calls in the reasoning trace | `MemoryToolset` exposes claim_emit / claim_search / claim_retract / improve |
| Cognee → explicit `forget` + periodic `improve` | `improve()` runs in v2.2 P28 heartbeat scheduler |
| Mem0 → multi-signal retrieval (semantic + BM25 + entity-link) | PPR fusion already does this; entity-link is the PPR seed |

### Identity — what does NOT change

The fourteen v1 / v2 / v2.1 / v2.2 / v2.3 / v2.4 invariants carry
forward verbatim. v2.5 adds two more, scoped to memory retrieval:

17. **Every claim retrieval respects temporal validity.** Queries
    against the Provenance Ledger filter by `active_at(query_ts)` —
    claims whose `valid_at ≤ query_ts < invalid_at` window matches.
    Stale facts are visible in the audit log but excluded from active
    retrieval.
18. **Every memory op is a tool call in the HIR trace.** Claim
    emission, search, retraction, and consolidation each emit a
    typed HIR event — auditable, replayable, debuggable.

---

## §1 — Architecture

```mermaid
flowchart TB
    Loop["Agent loop (block 01)"]

    subgraph PPR["P42 — PPR fusion retrieval"]
        EE["Entity extractor<br/>(query → entity ids in graph)"]
        Walk["PPR walk<br/>(seeds + teleport α=0.15)"]
        Embed["Dense embedder<br/>(claim text → vector)"]
        Fuse["Score fusion<br/>α * cosine + (1-α) * PPR"]
    end

    subgraph Temporal["P43 — Temporal validity"]
        Schema["Claim.valid_at / invalid_at"]
        Active["active_at(ts) filter"]
        Retract["retract() auto-sets invalid_at"]
    end

    subgraph Tools["P44 — Memory tools"]
        Emit["memory.claim_emit"]
        Search["memory.claim_search"]
        Retr2["memory.claim_retract"]
        Improve["memory.improve"]
    end

    Loop -->|tool call| Emit
    Loop -->|tool call| Search
    Loop -->|tool call| Retr2
    Loop -.heartbeat.-> Improve

    Emit --> ProvLedger["ProvenanceLedger"]
    Search --> Active
    Active --> Walk
    Active --> Embed
    Walk --> Fuse
    Embed --> Fuse
    Fuse --> Search
    Retr2 --> Retract
    Retract --> Schema
    Schema --> ProvLedger

    classDef new fill:#ffe0b2,stroke:#e65100,stroke-width:2px
    class PPR,Temporal,Tools new
    class Loop,ProvLedger existing
```

### Package map (deltas vs v2.4)

| Package | Status |
|---|---|
| `polaris-core/memory` | **Heavy expansion (P42 + P43 + P44)** — `ppr_fusion.py`, `memory_tools.py`, extended `Claim`/`ProvenanceLedger` |
| `polaris-core/observability` | Extended (P44) — new HIR event kinds for memory ops |

---

## §2 — Phases P42 through P44

### P42 — PPR fusion retrieval

**Why now.** Polaris's existing claim retrieval is flat-text BM25 +
optional dense embedding. The HippoRAG 2 paper shows full-body
+ entity-graph PPR fusion sweeps multiple QA benchmarks
simultaneously; the algorithm is a drop-in over the existing Program
Graph. This is the highest-leverage memory upgrade in the entire
stack per [docs/184](../../docs/184-strongest-memory-techniques-synthesis-may-2026.md).

**Source artefacts.** [HippoRAG 2 (arXiv:2502.14802)](https://arxiv.org/abs/2502.14802),
ICML 2025; the existing `polaris-core/memory/graph/store.py`
`ProgramGraph`; the existing `polaris-core/memory/provenance/ledger.py`
`ProvenanceLedger`.

**Concrete deliverables.**

```text
packages/polaris-core/src/polaris_core/memory/
  ppr_fusion.py              # NEW —
                             # class PersonalizedPageRank:
                             #   walk(seeds, alpha=0.15, max_iters=20,
                             #        tol=1e-6) -> dict[node_id, weight]
                             #
                             # class EntityExtractor (Protocol):
                             #   extract(query) -> tuple[node_id, ...]
                             # class TitleEntityExtractor: default
                             #   (matches query tokens against node titles).
                             #
                             # class Embedder (Protocol):
                             #   embed_batch(texts) -> list[list[float]]
                             # class HashEmbedder: zero-dep deterministic
                             #   stub for tests + cold-start (mirrors
                             #   harness-skill-router/tier_2_embedding).
                             #
                             # class PPRRetriever:
                             #   .build_index(graph, claims) — embed claims,
                             #     index entity-anchor map.
                             #   .retrieve(query, top_k=10, alpha=0.5) ->
                             #     list[(claim_id, score)]
                             #     # alpha balances cosine vs PPR
```

**Polaris-specific design choices.**

1. **Entity extractor is a Protocol.** Default `TitleEntityExtractor`
   is dependency-free (matches query tokens against graph node
   titles). LLM-backed extractors land later as overrides.
2. **Embedder is a Protocol.** Default `HashEmbedder` produces
   deterministic vectors with zero dependencies — works in CI.
   Production wires BGE-M3 or Voyage-3.5.
3. **PPR walk uses sparse iteration.** For a graph of 10K nodes the
   walk converges in <20 iterations at sub-100ms; we don't materialise
   the transition matrix.
4. **Score fusion is `alpha * cosine + (1-alpha) * PPR_score`**,
   alpha=0.5 default. Configurable; 0.0 = PPR-only, 1.0 = dense-only.
5. **Anchor mapping** — each claim with a `program_node_id` is anchored
   at that node. Claims without anchors fall back to entity matching
   over the claim text.

**Bright-line gates added.**

```
BL-PPR-COST                 PPR walk cost-capped per query; over-cap
                            queries fall back to dense-only retrieval.
BL-PPR-INDEX-STALE          Claims indexed with a stale embedding-model
                            version are flagged for re-embedding;
                            retrieval still works but emits a warning.
```

**Success criteria.**

- ✅ Hit@1 ≥ 80% on a planted 100-claim research bench (baseline
  flat-retrieval ~50%).
- ✅ Retrieval latency p95 < 100ms for 1K-claim catalogs, < 300ms for
  10K-claim catalogs.
- ✅ Stub embedder + entity extractor pass all integration tests
  without external dependencies.
- ✅ All 641 existing polaris tests still pass.

**Effort.** ~2 weeks.

---

### P43 — Temporal validity on claims

**Why now.** Graphiti / Zep show `valid_at`/`invalid_at` is the
cleanest pattern for facts that change. Polaris's existing
`RED-RETRACTED` tier is a special case; v2.5 generalises it. Without
temporal validity, retracted claims silently re-surface in retrieval
results, corrupting downstream synthesis.

**Source artefacts.** [Graphiti / Zep](https://github.com/getzep/zep);
the existing `Claim` schema + `ProvenanceLedger`.

**Concrete deliverables.**

```text
packages/polaris-core/src/polaris_core/memory/provenance/ledger.py
  # EXTEND
  # Claim schema additions:
  #   valid_at: float          # default = emitted_ts
  #   invalid_at: float | None # None = still valid
  #   retraction_reason: str   # populated when invalid_at is set

packages/polaris-core/src/polaris_core/memory/provenance/temporal.py
  # NEW
  # ProvenanceLedger methods:
  #   retract(claim_id, *, reason, retraction_ts=None) -> Claim
  #   active_at(query_ts=None) -> tuple[Claim, ...]
  #   active_now() -> tuple[Claim, ...]   # convenience for query_ts=now
  #
  # Re-validation (rare; user-driven):
  #   un_retract(claim_id, *, reason) -> Claim
  #   # invalid_at -> None; appends a re-validation row to the ledger.
```

**Polaris-specific design choices.**

1. **Append-only.** A retracted claim is *not* deleted; the original
   row stays in the JSONL ledger. A retraction row is appended with
   `retraction_reason` + `retraction_ts`. Audit chain is unbroken.
2. **`active_at` is the new default for retrieval.** PPR fusion
   (P42) wraps its claim search with `active_at(query_ts)` — only
   claims valid at the query's logical time are surfaced.
3. **Composes with RED-RETRACTED tier.** The existing
   `polaris-trust.RetractionWatchDB` continues to mark retracted
   DOIs at fetch time (v2.1 P22). When a claim's evidence trips
   retraction-watch, `Claim.retract()` is auto-called by the trust
   gate.
4. **Backwards compatibility.** Existing claims without `valid_at`
   default to `valid_at = emitted_ts`, `invalid_at = None`.

**Bright-line gates added.**

```
BL-CLAIM-RETRACT-AUDIT      A retraction must include a reason string;
                            silent retractions refused. Audit trail
                            unbroken.
BL-CLAIM-TEMPORAL-LEAK      A retrieval that bypasses `active_at` and
                            surfaces an invalid-at-query-ts claim is
                            blocked unless explicitly opt-in via
                            `include_retracted=True` (HITL-gated).
```

**Success criteria.**

- ✅ Retracted claims excluded from `active_at(now)` retrieval at 100%.
- ✅ Audit chain queryable: every `retract()` call recorded with
  reason + timestamp.
- ✅ Backwards compat: existing 641 polaris tests pass without code
  changes; legacy claims read with default `valid_at = emitted_ts`.

**Effort.** ~1.5 weeks.

---

### P44 — Memory tool-call surface

**Why now.** Letta argues memory ops should be agent tool calls in
the reasoning trace, not out-of-band runtime infrastructure. Polaris
already has the HIR observability bus; v2.5 wires memory ops to it so
every claim emission, search, retraction, and consolidation is
visible in the agent trace — auditable, replayable, debuggable.

**Source artefacts.** [Letta](https://github.com/letta-ai/letta) (the
inversion); the existing `polaris-core/observability/hir.py`
`HIREventKind` + `HIREmitter`.

**Concrete deliverables.**

```text
packages/polaris-core/src/polaris_core/memory/
  memory_tools.py            # NEW —
                             # class MemoryToolset:
                             #   .claim_emit(text, evidence,
                             #               program_node_id?, valid_at?)
                             #     -> Claim
                             #   .claim_search(query, top_k=5,
                             #                 active_at?, alpha=0.5)
                             #     -> tuple[Claim, ...]
                             #   .claim_retract(claim_id, reason)
                             #     -> Claim
                             #   .improve(half_life_days=30)
                             #     -> ImproveResult
                             #
                             # Each method:
                             #   1. Emits HIR event with op + payload.
                             #   2. Calls underlying primitive
                             #      (ProvenanceLedger / PPRRetriever).
                             #   3. Emits HIR event with result.

packages/polaris-core/src/polaris_core/observability/hir.py
  # EXTEND
  # New HIREventKind values:
  #   MEMORY_CLAIM_EMIT_START / .end
  #   MEMORY_CLAIM_SEARCH_START / .end
  #   MEMORY_CLAIM_RETRACT
  #   MEMORY_IMPROVE_START / .end
```

**Polaris-specific design choices.**

1. **Composable with existing ClaimGate.** `claim_emit` runs the
   v2.2 three-gate AND (ClaimGate × AttributionAlignmentGate ×
   TriangulationGate) before persisting. Bright-line trips abort the
   emit and emit a `MEMORY_CLAIM_EMIT_END` HIR event with `ok=False`.
2. **`improve()` is the heartbeat hook.** Polaris's v2.2 P28
   Consolidation cycle calls `MemoryToolset.improve()` to (a)
   re-validate stale claims via drift detection, (b) decay scores by
   age, (c) consolidate near-duplicate claims. Returns
   `ImproveResult` recording counts.
3. **Tools surface is opt-in.** The existing claim-emit path
   (Polaris's auto_creator + research-lit skill) keeps working
   exactly as before; `MemoryToolset` is an *additional* surface for
   agents that want explicit memory ops in their reasoning.

**Bright-line gates added.**

```
BL-MEMORY-TOOL-COST         Memory tool calls count against the
                            program's cost envelope; over-cap calls
                            queue, not skip.
```

**Success criteria.**

- ✅ Every memory op emits a typed HIR event; trace is replayable.
- ✅ `claim_emit` enforces the v2.2 three-gate AND; bright-line
  trips visible.
- ✅ `improve()` runs in the heartbeat scheduler without blocking
  the loop.
- ✅ All 641 existing polaris tests pass.

**Effort.** ~1.5 weeks.

---

## §3 — Cross-cutting invariants (added by v2.5)

17. **Every claim retrieval respects temporal validity.**
18. **Every memory op is a tool call in the HIR trace.**

---

## §4 — Sequencing

| Wave | Phases | Effort |
|---|---|---|
| **W0** | P42 PPR fusion retrieval | ~2 weeks |
| **W0** | P43 Temporal validity on claims | ~1.5 weeks |
| **W1** | P44 Memory tool-call surface | ~1.5 weeks |

Total: **~5 weeks** for the v2.5 surface. P42 + P43 are independent
and ship in parallel; P44 depends on both.

---

## §5 — Success criteria for v2.5 as a whole

- ✅ PPR fusion Hit@1 ≥ 80% on a planted research bench.
- ✅ Retracted claims 100% excluded from `active_at(now)` retrieval.
- ✅ Every memory op emits a typed HIR event.
- ✅ All 641 existing polaris tests still pass.
