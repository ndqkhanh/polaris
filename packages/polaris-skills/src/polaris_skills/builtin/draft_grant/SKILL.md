---
name: "draft-grant"
description: "Assemble a grant application + (bright-lined) submit it."
version: "0.1.0"
when_to_use: "When a program needs external funding and the PI is ready to commit to a deadline."
requires_evidence: true
tools_module: "tools"
bright_lines: ["BL-GRANT-SUBMIT", "BL-IRB-SUBMIT"]
---

# draft-grant

Assembles a grant document with the same structure as
`draft-preprint`, plus:

- A **Plan** section listing the milestones (`Task` nodes already in
  the graph).
- A **Budget** section with itemised compute / personnel costs.
- A **PI** declaration: every author + their institutional affiliation.

Two bright-lined submit tools:

- `submit_grant(slug, target)` — `BL-GRANT-SUBMIT`
- `submit_irb(slug, target)` — `BL-IRB-SUBMIT`

Both require explicit human confirmation in any non-YOLO mode.
