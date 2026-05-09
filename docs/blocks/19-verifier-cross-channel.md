---
title: "Block 19: Verifier (cross-channel)"
description: Re-fetch every cited source and verify support before the artifact ships.
---

# 19 · Verifier (cross-channel)

## What it is

A pre-output gate that walks every claim in a draft artifact, re-fetches
the cited source from a separate channel than the one used at retrieval
time (e.g., if the claim came from arXiv API, re-fetch from semantic
scholar), and checks that the cited content actually supports the claim.

Inspired by atlas-research's Citation Verifier and ARIS's
`/citation-audit`.

## Why it exists

So the Provenance Ledger is not just plumbing — every row gets a
cross-channel sanity check before the artifact ships.

## Invariants enforced

- Verifier model family differs from executor family
  ([block 02](02-cross-model-adversarial-pair.md)).
- Verifier verdicts (`supported`, `partial`, `unsupported`,
  `source_missing`) are always recorded in the Provenance Ledger.
- An `unsupported` verdict halts the artifact write and reopens the
  drafting loop.

## Relation to other blocks

- Reads from: [06 (provenance ledger)](06-provenance-ledger.md).
- Drives: [08 (ClaimGate)](08-hooks-and-claim-gate.md).
- Invoked by: [01 (loop)](01-agent-loop.md) at every artifact-write
  boundary.

## Phase status

- **Phase 1g**: ships the basic verifier with two channels (arXiv +
  OpenAlex).
