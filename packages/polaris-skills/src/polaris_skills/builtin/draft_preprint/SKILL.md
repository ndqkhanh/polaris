---
name: "draft-preprint"
description: "Assemble a long-form preprint draft from the program graph, claims ledger, and wiki notes."
version: "0.1.0"
when_to_use: "When the program has enough audited claims and analysis pages to warrant a paper-shaped draft."
requires_evidence: true
tools_module: "tools"
bright_lines: ["BL-PUBLISH-PREPRINT"]
---

# draft-preprint

Stitch existing program artefacts into a draft preprint:

1. `add_section(heading, body, claim_ids, citation_keys)` appends one
   section to the current draft.
2. `cite_paper(key, text, locator)` registers one bibliography entry.
3. `set_frontmatter(title, abstract, authors, venue)` declares the
   document metadata.
4. `render_draft()` writes the assembled markdown into the wiki at
   `draft-<doc-id>.md`.
5. `review_anonymity_check()` runs the anonymity scanner; required
   before any submit step.
6. `submit_preprint(slug, target)` is bright-lined under
   `BL-PUBLISH-PREPRINT` — confirmation is mandatory.

The skill **does not** invent claims; everything cited via
`claim_ids=` must already be in the provenance ledger or
ClaimGate will refuse the eventual submission.
