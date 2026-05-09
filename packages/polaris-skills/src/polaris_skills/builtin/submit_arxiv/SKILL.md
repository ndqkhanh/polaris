---
name: "submit-arxiv"
description: "Submit a rendered draft to arXiv. Bright-lined under BL-PUBLISH-PREPRINT."
version: "0.1.0"
when_to_use: "Only after the draft has cleared review-anonymity, review-claim-coverage, review-related-work."
requires_evidence: true
tools_module: "tools"
bright_lines: ["BL-PUBLISH-PREPRINT"]
---

# submit-arxiv

Calls `submit_preprint` with `target=arxiv`. Bright-line confirmation
is mandatory in any non-YOLO mode.
