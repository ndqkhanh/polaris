---
name: "author-fingerprint"
description: "Build a research portrait of one author from a list of their Works (P27)."
version: "0.1.0"
when_to_use: "When grading novelty against an author's prior output, or surfacing collaborators / venues."
requires_evidence: false
tools_module: "tools"
bright_lines:
  - BL-AUTHOR-PORTRAIT-PUBLISH
---

# author-fingerprint

Builds an :class:`AuthorFingerprint` from a list of an author's works.
Read-only; emits no claims and triggers no fetches by itself — the
caller passes the works in.

## Output

JSON with topic terms, top venues, output volume, year window.
Publishing the portrait as a research artefact requires HITL
(`BL-AUTHOR-PORTRAIT-PUBLISH`).
