---
name: "research-lit"
description: "End-to-end literature survey for one research question."
version: "0.1.0"
when_to_use: "When the program has a research question and needs a survey of the prior art with provenance-backed claims."
requires_evidence: true
tools_module: "tools"
bright_lines: []
---

# research-lit

Run a literature survey for one open research question.

## Inputs

- **question**: free-text research question (e.g. *"What are the main
  failure modes of retrieval-augmented generation?"*).
- **program_dir**: where to persist memory (graph, wiki, reasoning bank,
  provenance ledger, HIR events).

## Steps

1. **Search.** Call `lit_search(query)` and pick the top N candidate
   papers. The candidate set is recorded in the Program Graph as
   `Paper` nodes attached to a `Question` node.
2. **Fetch.** For each candidate, call `lit_fetch(paper_id)` to obtain
   the body. The fetched text is hashed and the hash is stored on the
   Paper node for tamper-evidence.
3. **Summarise.** For each fetched paper, call
   `lit_summarise(paper_id)` to produce a per-paper summary. The
   summary is written to the Research Wiki under a slug derived from
   the paper title.
4. **Synthesise.** Call `lit_synthesize(paper_ids)` to write a
   cross-paper synthesis page in the wiki and create one or more
   `Claim` nodes in the Program Graph.
5. **Provenance.** For every emitted claim, append a row to the
   Provenance Ledger via `lit_emit_claim(claim_id, text, evidence)`.
   ClaimGate (block 08) refuses to release a claim without provenance.
6. **Reviewer audit.** The cross-family reviewer model audits the
   synthesised claims against their evidence and writes a `verdict`
   to each claim's provenance row.

## Out of scope

- Running new experiments (that is the `experiment-design` skill).
- Drafting a paper (that is the `writing-paper` skill).
- Deciding *whether* to publish (that is the `publication-decision`
  skill, gated by bright-line BL-PUBLISH-PREPRINT).
