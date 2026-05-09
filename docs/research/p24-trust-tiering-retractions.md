---
title: "Phase 24 — Trust tiering and retraction watch"
description: ClaimGate refuses claims grounded in retracted or predatory evidence; trust labels travel with every Evidence row through to the published artefact.
---

# Phase 24 — Trust tiering and retraction watch

A literature retrieved from federated sources contains retracted papers,
withdrawn preprints, predatory-venue publications, and findings that
have been replicated *or* refuted. Treating all of those equally is
the failure mode that broke Galactica. ClaimGate (block 08) refuses
claims without provenance — it does not yet refuse claims grounded in
*retracted* provenance. P24 fixes that.

Source artefacts: Retraction Watch DB (CSV / API), OpenAlex authority
signals, ML Reproducibility Challenge, Replication Markets, COPE
retraction guidelines.

See [`POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`](../../POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md)
§3 P24 for full deliverables.

## Scope

- **New package `polaris-trust`** with:
    - `tiers.py` — `TrustTier` enum + scoring rules.
    - `retractions.py` — Retraction Watch DB sync + DOI lookup.
    - `authority.py` — OpenAlex h-index + venue tier features.
    - `replication.py` — Replication-tracker integration.
    - `claim_label.py` — apply tier to an Evidence row.
- **Hook** — `polaris_core.memory.hooks.trust_gate` runs at
  evidence-attachment time, labels the row, and rejects RED-tier
  evidence before ClaimGate sees it.
- **New skill** `replication-check` — given a claim, surface
  forward-citing replication papers.

## Trust tiers

| Tier | What it is |
|---|---|
| `T1-PEER-REVIEWED` | Published in venue with editorial review, not retracted |
| `T1-PREPRINT-VERIFIED` | Preprint with independent verification (replication / cited as evidence in Tier-1) |
| `T2-PREPRINT` | Preprint, no independent verification yet |
| `T2-CODE-RELEASE` | Code or model release with documentation, not externally validated |
| `T3-DISCUSSION` | Hacker News / Reddit / blog / social — novelty signal only |
| `T3-CLAIM-WITHOUT-EVIDENCE` | Web fetch with no Tier-1/2 corroboration |
| `RED-RETRACTED` | Retraction Watch hit, or arXiv withdrawn |
| `RED-PREDATORY` | Listed venue / publisher matches predatory-publishing flags |

## Polaris-specific design

1. **ClaimGate refuses RED-only.** Any claim whose evidence is
   exclusively `RED-*` is blocked at the gate.
2. **T3-only claims surface speculative.** Claims grounded only in
   Tier-3 evidence are marked `speculative` in every artefact.
3. **Trust labels travel inline.** Citation rendering shows
   `[1, T1]` vs `[2, T3-discussion]` — reviewers cannot miss it.
4. **Two-overlay rule for predatory flagging.** Demotion to
   `RED-PREDATORY` requires both a Beall-list-derivative hit AND a
   venue h5 below threshold. Single-signal hits warn but do not
   demote (false-positive guard).

## Bright lines added

- `BL-EVIDENCE-RETRACTED` — any claim attempting to ship with
  retracted evidence is blocked at ClaimGate. Override requires
  HITL with explicit acknowledgement.
- `BL-EVIDENCE-T3-ONLY` — claims grounded only in Tier-3 evidence
  (no Tier-1 or Tier-2 corroboration) require HITL in non-yolo
  postures.

## Success criteria

- 100% catch rate on a held-out test set of 200 retracted DOIs
  (Retraction Watch ground truth).
- Authority labels populated for ≥ 95% of fetched Works within one
  retrieval cycle.
- `replication-check` surfaces correct replication papers on a
  30-claim benchmark with ≥ 80% recall.
- ClaimGate rejection rate on intentionally seeded retracted-evidence
  claims: 100%.

## Cross-phase relations

- **Pre-requires**: P21 (Evidence schema with `trust_tier`).
- **Composes with**: P23 (decayed-evidence detection feeds retraction
  detection), P25 (triangulation respects tier asymmetries).
- **Extends**: block 08 (ClaimGate) with the retraction refusal rule.
