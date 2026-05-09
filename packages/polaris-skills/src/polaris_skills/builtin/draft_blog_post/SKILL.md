---
name: "draft-blog-post"
description: "Assemble a short, accessible blog-post draft from the program graph and claims ledger."
version: "0.1.0"
when_to_use: "When you want a public-facing summary of an audited finding (3-6 sections, ~1500 words)."
requires_evidence: true
tools_module: "tools"
bright_lines: ["BL-PUBLISH-REPO"]
---

# draft-blog-post

Same tool surface as `draft-preprint`; the only difference is the
expected shape — short, prose-heavy, no formal sections-and-references
academic structure. The reviewer pair audits the draft for
hand-waving (claim-coverage check) before render.
