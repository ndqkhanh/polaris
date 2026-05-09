---
title: "Phase 27 — Author and lab memory"
description: ORCID + ROR + Funder Registry as a people-and-organisations layer over the citation-graph substrate; conflict-of-interest surfacing and author fingerprints feed novelty scoring.
---

# Phase 27 — Author and lab memory

Research is done by people in labs. Tracking *who* did what amplifies
every other capability: novelty scoring (overlapping prior work from
the same lab), conflict-of-interest awareness (sponsor funded this
and the next study), reviewer suggestion, collaborator discovery.

P19 (KG substrate) is the cross-program memory; P22 is the world's
literature graph; P27 is the people-and-organisations layer that
joins them. Source artefacts: ORCID author records, ROR organisation
registry, OpenAlex author / institution endpoints, Crossref Funder
Registry, [Connected Papers](https://www.connectedpapers.com/about) /
[Research Rabbit](https://www.researchrabbit.ai/) author-graph
features.

See [`POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`](../../POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md)
§3 P27 for full deliverables.

## Scope

- **Author module** in `polaris-graph`:
    - `authors/orcid_sync.py` — pull ORCID record (with author consent).
    - `authors/fingerprint.py` — disambiguation across name variants.
    - `authors/dedupe.py` — cross-source author-id reconciliation
      (ORCID > OpenAlex > S2 > heuristic).
- **Institution module**:
    - `institutions/ror_sync.py` — ROR registry sync.
    - `institutions/affiliations.py` — author × time × institution.
- **Funder module**:
    - `funders/crossref_funders.py` — Funder Registry sync.
- **Two new skills**:
    - `author-fingerprint` — given an author, produce a research
      portrait (topics, top venues, collaborators, output volume,
      recency).
    - `conflict-check` — given (claim, draft authors), surface
      declarable conflicts of interest via Funder Registry + author
      affiliation.

## Polaris-specific design

1. **ORCID requires per-author opt-in.** Polaris does not pull
   ORCID data on a user's collaborators without consent. Opt-in
   handled at watch-registration time (P23).
2. **Author fingerprints feed `idea-triage`.** The novelty scorer
   gains an "overlap with known author" feature — a 6× stronger
   signal than keyword overlap.
3. **Conflict-of-interest is surfaced, not enforced.** The runtime
   does not refuse a draft because of a COI; it surfaces the COI to
   the user at the draft-review step. Declaration remains a human
   decision.
4. **Affiliation is time-keyed.** "Author X is at institution Y"
   only holds for a window. Time-keyed affiliations prevent
   anachronistic conflict claims.

## Bright lines added

- `BL-AUTHOR-PORTRAIT-PUBLISH` — publishing an author portrait or
  collaborator analysis as a research artefact requires HITL —
  author-portrait surfaces person-level data and may have ethical
  implications.

## Success criteria

- Author dedupe reaches ≥ 98% precision on a 200-author held-out
  test with name collisions.
- `conflict-check` surfaces seeded conflicts of interest with ≥
  90% recall.
- ORCID sync respects per-author opt-in 100% of the time (verified
  by a refusal test).
- Author fingerprints reduce novelty-scorer false-positives by
  ≥ 30% on a 100-idea benchmark.

## Cross-phase relations

- **Pre-requires**: P22 (canonical author ids), P19 (KG substrate
  to host cross-program author memory).
- **Composes with**: P4 (`idea-triage` novelty score), P23 (ORCID
  feeds for the author-watch target).
- **Touches**: block 14 (bright-line gates) — adds the
  publish-portrait gate.
