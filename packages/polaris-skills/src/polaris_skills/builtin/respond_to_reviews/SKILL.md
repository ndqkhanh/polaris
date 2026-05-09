---
name: "respond-to-reviews"
description: "Triage external reviews + assemble a structured response document."
version: "0.1.0"
when_to_use: "After a venue returns reviews and the program needs a tracked response."
requires_evidence: true
tools_module: "tools"
bright_lines: []
---

# respond-to-reviews

For each reviewer comment:

1. `record_comment(comment_id, reviewer, severity, text)` — append the
   comment to the review log.
2. `respond_to_comment(comment_id, response_text, action_taken,
   evidence_locator)` — record the author response. `action_taken` is
   one of `accept`, `reject_with_rationale`, `defer`. The
   `evidence_locator` field must point at a graph node, wiki page, or
   ledger row that justifies the response.
3. `render_response_letter(slug)` — write a markdown response letter
   to the wiki at `response-<slug>.md`, with one section per comment.
