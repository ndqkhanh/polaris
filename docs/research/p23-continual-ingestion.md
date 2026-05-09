---
title: "Phase 23 — Continual ingestion"
description: Watch-lists feed the daemon backlog at constant cycle cost — the daemon becomes an active reader, not a request handler.
---

# Phase 23 — Continual ingestion

Polaris's daemon (P7) is meant to run continuously, but its idle
policies (`sleep` / `housekeeping` / `self-evolve`) don't include
"pull the world's new evidence." P23 turns the daemon into an active
reader — watch-lists feed the program backlog, and claims expire
when their underlying evidence lapses.

The cost-discipline pattern is borrowed verbatim from
[Deep Researcher Agent](../../../../docs/160-deep-researcher-agent-24x7.md)
($0.08 per 24h cycle): state-transition polling, fast-slot novelty
scoring, smart-slot only on survivors.

See [`POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`](../../POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md)
§3 P23 for full deliverables.

## Scope

- **New package `polaris-watch`** with target adapters for: arXiv
  topics, arxiv-sanity-lite, ORCID author feeds, GitHub repos
  (release + watched files), generic RSS / Atom, Reddit subreddits,
  Hacker News (Algolia API).
- **Watch registry** — per-program list of follow-targets, persisted
  to `~/.polaris/programs/<id>/watch.jsonl`.
- **Cost-bounded poller** wrapping the zero-cost-monitor pattern from
  P13: a poll cycle has a fixed cost ceiling regardless of watch-list
  size.
- **Novelty scorer** (`novelty_scorer.py`) — fast-slot dedupe + relevance
  filter. Smart-slot `idea-triage` runs only on survivors.
- **Decayed-evidence detection** — when a watched author retracts a
  work, or arXiv supersedes v1 with v2, the watcher emits
  `Provenance.evidence-decayed`. Claims that depend on the decayed
  evidence are flagged for re-verification.
- **New daemon idle policy** — `bibliography_watch` (configurable
  cadence, default 6h).
- **CLI** — `polaris watch add | remove | list`.

## Workflow

```bash
polaris watch add --program thesis-2026 \
  arxiv-topic cs.LG --kw "memory tier" "long context"
polaris watch add --program thesis-2026 \
  author-orcid 0000-0001-2345-6789
polaris watch add --program thesis-2026 \
  github-repo huggingface/transformers --release-only

# Daemon idle policy fires on schedule:
#   pull new items from each target
#   novelty scorer filters: already in graph? off-topic for program?
#   survivors land in backlog as `triage` tasks
#   next active loop iteration runs `idea-triage` on them
```

## Polaris-specific design

1. **Watch is per-program, not per-user.** Three programs run by one
   researcher get three independent watch sets — no cross-program
   leakage by default.
2. **Constant-size cycle cost.** Watch poll has a hard ceiling per
   program per day; novelty scoring runs the fast slot only.
3. **Decayed evidence is data.** Retraction / withdrawal /
   supersession all surface as HIR events that trigger
   re-verification of dependent claims.

## Bright lines added

- `BL-WATCH-AUTO-INGEST` — auto-ingestion of a high-volume target
  (e.g. an arXiv category producing > N items/day) prompts to
  confirm the user wants the throughput.
- `BL-EVIDENCE-DECAYED` — decayed-evidence claims pause the program
  if not re-verified within a configured grace window.

## Success criteria

- Watch poll cycle cost ≤ $0.05 per program per day at default cadence.
- ≥ 95% recall on novel arXiv items within 24h for a tracked category.
- Decayed-evidence detection flags a manually retracted DOI within
  one poll cycle.
- Novelty scorer's false-positive rate ≤ 10% on a held-out test set.

## Cross-phase relations

- **Pre-requires**: P21 (federation), P13 (cost discipline pattern).
- **Enables**: P24 (decayed-evidence detection composes with
  retraction watch), P27 (ORCID feeds feed author memory).
- **Touches**: P7 daemon idle policies (adds one).
