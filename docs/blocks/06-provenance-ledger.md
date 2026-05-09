---
title: "Block 06: Provenance ledger"
description: Append-only ledger linking every emitted claim to evidence and a verifier verdict.
---

# 06 · Provenance ledger

## What it is

An append-only JSONL ledger at `.polaris/programs/<slug>/provenance.jsonl`.
Every claim Polaris writes into a final artifact (report, paper, slide deck)
must have a corresponding row:

```json
{
  "ts": "...",
  "claim_id": "...",
  "claim_text": "...",
  "evidence": [{"source": "wiki:paper:chen2025_factorized_gap", "span": "..."}],
  "verifier": {"model": "gpt-5.4-xhigh", "family": "openai", "verdict": "supported"},
  "artifact": {"path": "LIT_SURVEY.md", "section": "3.2"}
}
```

## Why it exists

So "I think this is true" never appears in Polaris output. Every claim has a
verifiable provenance row, written before the claim ships.

## Invariants enforced

- The [ClaimGate hook](08-hooks-and-claim-gate.md) refuses to write a
  final artifact unless every claim has a ledger row.
- Ledger rows are append-only; corrections ship as supersede edges.
- The verifier model in the ledger row MUST be different family than the
  executor that produced the claim — see
  [block 02](02-cross-model-adversarial-pair.md).

## Relation to other blocks

- Enforced by: [08 (ClaimGate)](08-hooks-and-claim-gate.md).
- Read by: [19 (verifier)](19-verifier-cross-channel.md), audit reports,
  sponsor reports.

## Phase status

- **Phase 1b**: ships the JSONL ledger and the ClaimGate hook.
