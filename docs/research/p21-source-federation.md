---
title: "Phase 21 — Source federation backbone"
description: Turn polaris-mcp from a stub into a real federation layer with nine Tier-1 source servers, hash-addressed cache, and per-source budgets — the load-bearing phase for everything in the v2.1 line.
---

# Phase 21 — Source federation backbone

Today's `research-lit` skill runs against an in-memory `LiteratureCorpus`
that the test suite injects. There is no live-source coverage at all —
block 17 (`polaris-mcp`) has been a stub since Phase 0. Without
federation, every later v2.1 phase (citation graph, continual
ingestion, trust tiering, triangulation) has no surface to plug into.
P21 is the load-bearing phase; everything after extends it.

The source artefacts are
[Atlas-Research's MCP source surface](../../../atlas-research/docs/system-design.md),
the [DeerFlow 2.0 patterns](../../../../docs/163-deer-flow-revisited-may-2026.md),
and the public APIs of OpenAlex / Semantic Scholar / Crossref / NCBI
E-utils / arXiv / GitHub / Hugging Face.

See [`POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`](../../POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md)
§3 P21 for full deliverables.

## Scope

- **Source router** (`polaris_mcp.router`) — ranks sources for a given
  `(domain, query, budget)` triple. Honours per-source rate limits
  and circuit-breaker state.
- **Hash-addressed cache** (`polaris_mcp.cache`) — every fetched body
  stored at `~/.polaris/cache/sha256/<aa>/<bb>/<full-hash>` with a
  sidecar `.meta.json` carrying `(source_kind, source_id,
  source_version, retrieved_at, content_type)`. Tamper-evidence on
  re-fetch.
- **Nine Tier-1 source MCP servers** (`polaris_mcp.servers/*`):
  arXiv, bioRxiv, OpenAlex, Semantic Scholar, Crossref, PubMed,
  GitHub, Hugging Face Hub, web-search (pluggable: Tavily / Brave /
  Exa / SerpAPI). Each ships with a contract test against the live
  API and a recorded-fixture replay test for CI.
- **Canonical `Work` record** (`polaris_mcp.schema.work`) —
  `Work(canonical_id, doi, arxiv_id, s2_id, openalex_id, …)`. The
  router dedupes across sources by joining on these IDs in priority
  order (DOI > arxiv_id > S2 > OpenAlex).
- **Extended `Evidence` schema** (`polaris_core.memory.evidence`) —
  adds `source_kind`, `source_id`, `source_version`, `retrieved_at`,
  `content_sha256`, `trust_tier`. Migration: legacy rows read as
  `trust_tier="legacy"`.
- **Source budgets in the cost router** (block 15) — web-search SaaS
  spend metered separately from LLM spend. Both visible in
  `BL-SPEND-OVER`.
- **CLI** — `polaris mcp add | remove | list | health | bench`.
- **First federation-aware skill** — `lit-search-multi` shipping
  alongside the existing `research-lit`, runs the same workflow
  against live federated sources.

## Bright lines added

- `BL-WEBFETCH-DOMAIN` — reaching outside an allowlisted domain set
  requires per-program HITL. Default allowlist: arxiv.org, *.biorxiv.org,
  openalex.org, semanticscholar.org, crossref.org, ncbi.nlm.nih.gov,
  github.com, huggingface.co.
- `BL-API-KEY-USE` — first use of a paid API per program (web search,
  Crossref Plus, Semantic Scholar API key) prompts.
- `BL-PII-FETCH` — any source kind that may surface PII (e.g.
  ClinicalTrials.gov, NIH RePORTER PI names) escalates in non-yolo
  postures.

## Success criteria

- Nine Tier-1 source MCP servers shipped with contract + replay tests.
- `lit-search-multi` skill returns ≥ 80% of the existing in-memory
  corpus's recall on a held-out 100-question benchmark, but against
  live sources.
- Hash-addressed cache hit rate ≥ 70% on the second run of an
  identical query within 24h.
- `polaris mcp health` reports per-source latency p50 / p95 + failure
  rate; circuit breaker trips on > 5 consecutive failures.

## Cross-phase relations

- **Pre-requires**: block 17 stub, P11 verifier (v2 line).
- **Enables**: P22 (citation graph substrate needs federated reach),
  P23 (continual ingestion poll targets), P24 (trust labels need
  source kind), P25 (triangulation needs multi-source evidence).
- **Touches but does not modify**: P12 Paper2Agent — the MCP servers
  it generates plug into the same federation router unchanged.
