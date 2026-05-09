---
name: "submit-conference"
description: "Submit a rendered draft to a conference / journal. Bright-lined under BL-PUBLISH-VENUE."
version: "0.1.0"
when_to_use: "Only after every review-* skill has passed and the venue CFP requirements are met."
requires_evidence: true
tools_module: "tools"
bright_lines: ["BL-PUBLISH-VENUE"]
---

# submit-conference

Calls `submit_venue` with the venue identifier (e.g. `NeurIPS-2026`).
Bright-line confirmation is mandatory in any non-YOLO mode.
