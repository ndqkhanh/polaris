---
name: "lit-graph-walk"
description: "Walk the citation graph from a seed paper, returning a budget-bounded densified subgraph (P22)."
version: "0.1.0"
when_to_use: "When a survey or related-work pass needs to follow citations forward (impact) or backward (foundations) from a seed paper."
requires_evidence: true
tools_module: "tools"
bright_lines:
  - BL-GRAPH-WALK-LARGE
---

# lit-graph-walk

Citation-graph walk over the v2.1 backbone (`polaris_graph.backbone`).
Reads OpenAlex (and S2 overlay where available); writes nothing.

## Inputs

- **seed**: canonical id (`doi:…`, `arxiv:…`, or `openalex:…`).
- **direction**: `"backward"` (references) or `"forward"` (cited-by).
- **max_works** (default 50). Caps at 5000 — anything larger trips
  `BL-GRAPH-WALK-LARGE`.
- **max_hops** (default 3).

## Output

A JSON document with the discovered Works (deduplicated) and the
edges traversed. Sufficient for the `related-work-builder` skill in
P22 to assemble a citation-grounded section.
