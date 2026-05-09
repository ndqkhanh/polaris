---
title: "Block 11: Domain shell"
description: Pluggable per-discipline modules. Each domain knows its evidence types, citation conventions, venues, and ethics gates.
---

# 11 · Domain shell

## What it is

A plug-in that teaches Polaris how to behave inside one discipline. A domain
shell ships:

- A list of **evidence types** the domain accepts (e.g., bio: UniProt
  records, PDB structures, PubMed abstracts; math: Lean proofs, formal
  statements; ML: training-curve JSONs, model checkpoints).
- A **citation convention** (CSL style, BibTeX templates, in-text format).
- A **venue list** with venue-specific style files and page limits.
- A set of **evaluation criteria** the domain expects (faithfulness for
  bio, machine-checkability for math, reproducibility for ML).
- A set of **ethics gates** that subclass [block 14](14-bright-line-gates.md)
  for the discipline (IRB for social, dual-use for bio, biosafety for
  wet-lab adjacent).

## Why it exists

So Polaris can serve a biomedical researcher and a mathematician without
either of them feeling that the tool is biased toward the other's domain.
ARIS skews ML by accident; Polaris treats domain as a first-class plug-in
slot.

## Invariants enforced

- Loading a domain shell is idempotent.
- Two shells cannot register the same `domain_id`.
- A skill marked `domain: any` works in every shell; a skill marked
  `domain: ml` refuses to dispatch in another shell.

## Relation to other blocks

- Loaded by: [01 (loop)](01-agent-loop.md).
- Adds gates to: [07 (permission bridge)](07-permission-bridge-research-edition.md),
  [14 (bright-line gates)](14-bright-line-gates.md).

## Phase status

- **Phase 2**: ML shell ships. (Closest match to ARIS's coverage.)
- **Phase 6**: bio, math, physics, social, engineering ship one per
  quarter.
