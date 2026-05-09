---
name: "review-related-work"
description: "Verify every cited paper in the draft has a Paper node in the program graph."
version: "0.1.0"
when_to_use: "Before submission, to catch dangling citations that were never grounded."
requires_evidence: false
tools_module: "tools"
bright_lines: []
---

# review-related-work

Calls `review_related_work_check`. Returns `related-work-grounded (N citations)` or
raises with the missing keys.
