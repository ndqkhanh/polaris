---
title: "Phase 8 — MEMTIER tiered memory upgrade"
description: Replace flat-text memory with episodic JSONL + LLM-distilled semantic facts + 5-signal retrieval, closing the 14pp/72h degradation curve measured by MEMTIER.
---

# Phase 8 — MEMTIER tiered memory upgrade

P0–P7 gave Polaris a working filesystem-first memory layer (Program
Graph, Research Wiki, ReasoningBank, Provenance Ledger). It is sound
architecture but does not implement MEMTIER's tiered structure or its
five-signal retrieval engine. The MEMTIER paper (arXiv:2605.03675)
measured a **14-percentage-point tool-execution-success degradation
across 72-hour operation windows** on flat-Markdown agent memory and
named four compounding failure modes: context collapse (file-cap
truncation), compaction discontinuity (62% behavioural-break rate),
structural blindness (entity-vs-incidental-co-occurrence confusion),
and the absence of an attribution loop.

P8 closes all four. It introduces an episodic JSONL store with an
asynchronous consolidation daemon, an LLM-distilled semantic facts
tier, a five-signal weighted retrieval engine with cognitive-weight
attribution, and a two-stage scoping pipeline (semantic → episodic).
The existing memory substrates (Program Graph, ReasoningBank,
Provenance Ledger) are retained as upper-tier indices that ride on top
of MEMTIER.

## Scope

- **Episodic JSONL store** (new
  `polaris_core.memory.episodic`):
    - Per-day files at
      `~/.polaris/workspace/<program>/memory/episodic/YYYY-MM-DD.jsonl`.
    - Append-only, project-scoped, agent-private by default.
    - Schema: `id`, `timestamp`, `session_id`, `project`, `content`,
      `tokens`, `promoted` (Boolean), `cognitive_weight` ∈ [-1, 1]
      initialised to 0.
- **Semantic facts tier** (new
  `polaris_core.memory.semantic`):
    - Project-shared, time-invariant, distilled by an LLM extractor
      (DeepSeek-V4-Flash class) running asynchronously.
    - Tagged with origin agent + source `session_ids`.
    - Heuristic KV-pattern fallback for offline / no-API mode.
- **Procedural skills tier** (existing skill library, tier-boosted):
    - Reuse `polaris_skills` library; tier multiplier µ = 1.4 vs
      semantic 1.2 vs episodic 1.0.
- **Five-signal retrieval engine** (new
  `polaris_core.memory.retrieval`):
    - `S(q, m_i) = w · ϕ(q, m_i)` where
      `ϕ = [ϕ_sem, ϕ_bm25, ϕ_decay, ϕ_cw, ϕ_tier]`.
    - Default weights `w₀ = [0, 0.35, 0.25, 0.25, 0.15]`.
    - BM25 (k1=1.5, b=0.75); 14-day half-life decay
      (λ = 0.05); BM25 bypass at score > 2.0.
    - Tier boost applied as additive bonus outside the dot product.
- **Two-stage retrieval pipeline** (new
  `polaris_core.memory.two_stage`):
    - Stage 1: BM25 over semantic tier → top-5 relevant
      `session_ids`.
    - Stage 2: episodic entries scoped to those sessions, scored
      with full five-signal formula.
    - Top-k packed into 300-token (default) injection budget;
      configurable up to 600.
- **Cognitive-weight attribution loop** (new
  `polaris_core.memory.cognitive_weight`):
    - At `agent_end`, walk the session's tool-call log; attribute each
      call to the memory entries that informed it.
    - **Path A (default)**: lexical Jaccard fallback — coarse but
      cheap and always available.
    - **Path B (P8.1 sub-phase)**: SGLang logprob attribution when an
      SGLang-compatible runtime is available.
    - Update `cognitive_weight` on each implicated entry with an
      outcome-weighted delta; clamp to [-1, 1].
- **Asynchronous consolidation daemon** (new
  `polaris_core.memory.consolidation`):
    - Runs off the agent's critical path on a configurable cadence
      (default: every 6 hours when the daemon is idle).
    - Reads recent episodic JSONL clusters; produces distilled
      semantic facts via heuristic + LLM extraction; Jaccard-dedups
      against existing facts; writes to the semantic tier.
    - Cost-amortised: ~$0.05 per 500 episodic clusters at
      DeepSeek-V4-Flash class pricing.
- **Lifecycle hook integration** (extends existing `polaris_core.hooks`):
    - `before_prompt_build`: invoke two-stage retrieval, prepend
      top-k entries.
    - `agent_end`: walk tool-call log, run attribution, update
      cognitive weights, trigger consolidation daemon.
- **Migration ingestion** (one-shot, in P8.0a):
    - Existing `ReasoningBank`, `ProgramGraph` nodes, and
      `Research Wiki` content → semantic tier with appropriate
      tier-boost weights.
    - Existing `Provenance Ledger` → unchanged (orthogonal substrate).
    - New episodic stream begins fresh from P8 cutover.

## Out of scope

- **Dense retrieval** (the `ϕ_sem` weight stays at 0 in P8.0/P8.1).
  Phase 3 of MEMTIER — dense retrieval transition with strict BM25
  normalisation — is split into a separate sub-phase **P8.2** so we
  ship the architecture first, then move the binding ceiling. The
  multi-session-synthesis (0.180) and temporal-reasoning (0.316)
  ceilings the MEMTIER paper diagnoses are *expected to remain*
  through P8.0 and P8.1; closing them is a P8.2 deliverable.
- **PPO retrieval-weight learning** (the paper's Phase 2b). The
  three-layer-invariance result shows weights cannot move within a
  BM25-dominated linear combination, so we ship the infrastructure
  but defer training until after P8.2 dense retrieval lands.
- **Knowledge-graph-style typed relations**. P19 will add the
  cross-program KG; P8's semantic tier is flat distilled facts.
- **Multi-tenant memory isolation across users** (separate concern;
  defer to P14 surfaces work).

## New bright lines

- **`BL-MEMORY-WIPE`** — destructive operations on the episodic
  store, the semantic tier, or the cognitive-weight side-cars require
  explicit confirmation. Unrecoverable by design.
- **`BL-RETRIEVAL-DISABLED`** — running an externalisable workflow
  with retrieval disabled (`memory.enabled: false`) requires
  HITL-confirmed escalation; the resulting outputs lose the
  faithfulness guarantees the rest of the system depends on.

## Acceptance criteria

- **AgentRun-72 protocol**: tool-execution-success degradation across
  a 72-hour autonomous operation ≤ 5pp (vs MEMTIER's measured 14pp on
  flat memory).
- **LongMemEval-S benchmark** with a Qwen2.5-7B-class generator on a
  consumer-GPU configuration: overall accuracy ≥ 0.382 (matching the
  MEMTIER + semantic-pre-population baseline).
- **Single-session recall** (LongMemEval-S categories
  `single-session-user` and `single-session-assistant`): ≥ 0.686.
- **Consolidation daemon cost**: ≤ $0.10 per 500 episodic clusters,
  amortised across normal daemon operation.
- **Two-stage scoping ablation**: removing the semantic-first stage
  measurably degrades accuracy by ≥ 3pp (validating that the
  architecture, not BM25 alone, is doing the work).
- **Cognitive-weight attribution loop**: closed-loop test where a
  deliberately-misleading memory entry receives negative CW after
  causing tool-call failure on the next session, demonstrating
  online learning without RL machinery.
- **Multi-agent isolation**: subagent A's episodic entries are not
  visible to subagent B unless promoted to semantic; cross-agent
  contamination test passes.

## Migration from existing P0–P7

The existing memory substrates *do not disappear*. They become layers
in a richer hierarchy:

```
1. Episodic JSONL                    ← P8 (new; primary write target)
2. Semantic facts                    ← P8 (new; LLM-distilled)
3. Procedural skills                 ← P0–P7 (existing; tier-boosted)
4. ReasoningBank patterns            ← P0–P7 (existing; high-tier semantic)
5. Program Graph                     ← P0–P7 (existing; entity index)
6. Provenance Ledger                 ← P0–P7 (existing; immutable audit)
7. Reproducibility manifests         ← P0–P7 (existing; recipe hashes)
```

A one-shot migration script in `polaris-core` walks existing
`ReasoningBank` and `Program Graph` entries and writes them to the
new semantic tier with appropriate tier-boost weights and origin
metadata. The `Provenance Ledger` remains the orthogonal claim-audit
substrate untouched by P8.

## Source artefacts

- [`/docs/151-memtier-why-flat-memory-breaks-at-72-hours.md`](../../../docs/151-memtier-why-flat-memory-breaks-at-72-hours.md)
- [`/docs/152-memtier-3-tier-architecture-and-retrieval.md`](../../../docs/152-memtier-3-tier-architecture-and-retrieval.md)
- [`/docs/153-memtier-llm-distillation-and-the-three-invariants.md`](../../../docs/153-memtier-llm-distillation-and-the-three-invariants.md)
- Robertson et al. 1994 — Okapi BM25 defaults (k1=1.5, b=0.75).
- Wu et al. 2025 — LongMemEval-S benchmark (arXiv:2501.08956).

## Estimated effort

~4–6 weeks of focused engineering. The largest single item is the
consolidation daemon's LLM-extraction pipeline plus deduplication
logic; the retrieval engine itself is ~2 weeks; lifecycle hooks +
migration ingestion are ~1 week.

P8.2 (dense retrieval transition) is a separate ~2-week sub-phase
that lands after the architecture has stabilised in production.
