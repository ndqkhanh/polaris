---
name: "conflict-check"
description: "Surface declarable conflicts of interest from shared funders (P27)."
version: "0.1.0"
when_to_use: "Before drafting a related-work or review section that cites papers possibly funded by the same source as the authors."
requires_evidence: false
tools_module: "tools"
bright_lines: []
---

# conflict-check

Returns the structural COI signals computed by
:meth:`FundingRegistry.conflicts`. The runtime surfaces these to the
user; declaration remains a human decision.
