---
name: "review-claim-coverage"
description: "Verify every emitted claim in the provenance ledger is referenced by at least one section of the draft."
version: "0.1.0"
when_to_use: "Before submission, to catch results that were emitted but never wired into the paper."
requires_evidence: false
tools_module: "tools"
bright_lines: []
---

# review-claim-coverage

Calls `review_claim_coverage_check` over the active draft and ledger.
Returns `coverage-complete (score=...)` or raises with the missing
claim ids.
