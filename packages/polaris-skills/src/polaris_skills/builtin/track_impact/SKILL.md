---
name: "track-impact"
description: "Track external citations, mentions, and follow-up work for a shipped program."
version: "0.1.0"
when_to_use: "After camera-ready, to record downstream impact in `impact.jsonl`."
requires_evidence: false
tools_module: "tools"
bright_lines: []
---

# track-impact

Append-only impact log:

- `track_impact(kind, source, ref)` — `kind` ∈ {`citation`, `mention`,
  `follow_up`}.

Used by `polaris_ops.sponsor_report` to produce the impact section of
the next sponsor report.
