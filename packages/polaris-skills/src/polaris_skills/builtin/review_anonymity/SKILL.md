---
name: "review-anonymity"
description: "Scan a draft for review-anonymity violations (URLs, names, ORCIDs, institution leaks)."
version: "0.1.0"
when_to_use: "Before any blind-review submission to verify the public-facing draft is clean."
requires_evidence: false
tools_module: "tools"
bright_lines: []
---

# review-anonymity

Pure-inspection skill that calls `review_anonymity_check`. Returns
`anonymity-clean` or raises `ToolError` listing the violation classes
detected.
