---
name: "replication-check"
description: "Given a claim's DOI, surface forward-citing papers that replicate, partially replicate, or refute it (P24)."
version: "0.1.0"
when_to_use: "When verifying whether a load-bearing claim has been independently replicated."
requires_evidence: true
tools_module: "tools"
bright_lines: []
---

# replication-check

Surfaces replication links from the v2.1 :class:`ReplicationTracker`
for one DOI. Read-only; emits no claims itself.

## Inputs

- **doi**: the original paper's DOI.

## Output

A JSON list of `(replicating_doi, outcome)` pairs, with `outcome` in
`{"supports", "partial", "refutes", ""}`.
