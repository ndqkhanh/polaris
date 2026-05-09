---
title: "Phase 22 — Citation graph substrate"
description: Wrap OpenAlex + Semantic Scholar as a navigable citation-graph substrate the Program Graph cross-references — the literature-side counterpart of the P19 cross-program KG.
---

# Phase 22 — Citation graph substrate

Once federation exists (P21), the next 10× capability is *navigation*.
A senior researcher does not search for a paper; they follow citations
forward (impact) and backward (foundations). OpenAlex (250M+ open
scholarly works) and Semantic Scholar (200M+ papers, TLDR summaries,
"influential citation" flags) both expose the citation graph as an
API — but neither is a memory layer. P22 wraps them as a Polaris-
native substrate that the existing Program Graph (block 03) cross-
references by canonical id.

This is the literature-side counterpart of [P19's cross-program KG](p19-knowledge-graph-substrate.md):
P19 is *Polaris's own programs* as a graph; P22 is *the world's
literature* as a graph. Both are read-mostly substrates the agent
walks.

See [`POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`](../../POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md)
§3 P22 for full deliverables.

## Scope

- **New package `polaris-graph`** with:
    - `backbone.py` — OpenAlex + S2 unified Work graph behind one API.
    - `walk.py` — forward / backward / breadth / influential walks
      with hard budget envelopes (`max_works`, `max_hops`, `max_usd`).
    - `densify.py` — co-cited and co-cited-by neighbourhood pulls.
    - `fingerprint.py` — author / lab / venue fingerprints.
    - `sync.py` — pull updates for tracked Works (idle policy hook).
- **Literature side of the program graph** (`polaris_core.memory.graph.literature`)
  cross-referenced to `polaris-graph` by canonical_id. New edge kinds:
  `cites`, `cited_by`, `co_authors_with`, `same_lab_as`,
  `same_venue_as`, `replicated_by`, `refuted_by`, `withdrawn`.
- **Two new skills**:
    - `lit-graph-walk` — given a seed paper, walk N hops and return a
      densified subgraph.
    - `related-work-builder` — given a draft section, assemble a
      citation-graph-grounded related-work list.

## Polaris-specific design

1. **Backbone is OpenAlex; S2 is overlay.** OpenAlex has the
   broadest open licence and the cleanest graph schema. Polaris
   reads OpenAlex as primary and joins S2 fields where present.
2. **The graph is read-mostly.** Polaris does not edit upstream.
   Program-specific annotations (novelty scores, replication labels)
   live on the Program Graph side, joined by canonical_id.
3. **Walks are cost-bounded.** Block 15 enforces `max_usd`;
   `BL-GRAPH-WALK-LARGE` escalates for `max_works > 5000`.
4. **Fingerprints feed novelty.** `idea-triage` (existing P4 skill)
   gains an "overlap with N papers from the same lab in the last 18
   months" feature — a 6× stronger signal than keyword overlap.

## Bright lines added

- `BL-GRAPH-WALK-LARGE` — walks where estimated `max_works > 5000`
  require HITL approval (slow + costly).

## Success criteria

- Citation graph walk over a 5-hop neighbourhood completes in
  p95 < 15s with the cache warm, ≤ $0.10 cost per walk.
- `related-work-builder` produces sections with ≥ 90% reviewer-
  accepted citations on a 30-paper held-out benchmark (vs
  `research-lit`'s current ~70%).
- Author fingerprint dedupe reduces double-counted citations by
  ≥ 95% on a held-out test set spanning 50 authors with name
  collisions.

## Cross-phase relations

- **Pre-requires**: P21.
- **Enables**: P23 (watch-list dedupe needs canonical ids), P25
  (triangulation reads citations for cross-source agreement), P26
  (domain-aware routing reads source priorities), P27 (author
  fingerprint backbone).
