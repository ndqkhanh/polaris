---
name: "submit-openreview"
description: "Submit a rendered draft to OpenReview. Bright-lined under BL-PUBLISH-VENUE."
version: "0.1.0"
when_to_use: "Only after the draft has cleared all review-* checks and the venue's CFP requirements are met."
requires_evidence: true
tools_module: "tools"
bright_lines: ["BL-PUBLISH-VENUE"]
---

# submit-openreview

Calls `submit_venue` with the OpenReview-hosted venue id. Bright-line
confirmation is mandatory in any non-YOLO mode.
