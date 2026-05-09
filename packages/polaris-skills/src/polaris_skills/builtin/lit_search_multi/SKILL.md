---
name: "lit-search-multi"
description: "Multi-source literature search via the federated source router (P21). Returns deduplicated Work records ranked across registered sources."
version: "0.1.0"
when_to_use: "When the program needs current literature from live sources (arXiv, OpenAlex, Crossref, …) rather than an injected corpus."
requires_evidence: true
tools_module: "tools"
bright_lines:
  - BL-WEBFETCH-DOMAIN
  - BL-API-KEY-USE
---

# lit-search-multi

Multi-source literature search powered by the v2.1 federation router.
Where `research-lit` runs against an in-memory `LiteratureCorpus`,
`lit-search-multi` runs against the live source servers registered
in `polaris-mcp` — arXiv, OpenAlex, Crossref by default.

## Inputs

- **query**: free-text research query.
- **limit**: number of deduplicated Work records to return (default 10).
- **kinds** (optional): tuple of `source_kind` values restricting which
  sources participate (e.g. `("arxiv", "openalex")`).

## Steps

1. **Federate.** Call `multi_search(query, limit, kinds)` which fans
   out to every enabled source whose circuit-breaker is closed,
   collects raw results, dedupes by canonical id (DOI > arXiv >
   Semantic Scholar > OpenAlex), and returns up to `limit` Works.
2. **Hash-and-cache** every fetched body via the
   :class:`HashAddressedCache`. The sidecar metadata captures
   `(source_kind, source_id, source_version, retrieved_at,
   content_type)` so re-fetch produces a tamper-evidence event on
   hash mismatch.
3. **Emit Evidence rows** with the v2.1 federated-source fields
   populated: `source_kind`, `source_id`, `source_version`,
   `trust_tier="legacy"` (P24 will label later), `hash`,
   `captured_ts`. ClaimGate (block 08) refuses the claim emission if
   the evidence lacks these fields.

## Out of scope

- Deciding *which* sources to query for *which* domain — that is
  P26 (domain-aware routing).
- Trust labelling — P24 owns it.
- Citation-graph navigation — P22 owns it.
