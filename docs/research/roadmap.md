---
title: Roadmap
description: Polaris's multi-phase plan from Phase 1 runtime baseline through Phase 27 author-and-lab memory.
---

# Roadmap

Polaris ships in twenty-eight phases (P0 + P1 through P27). Phases 0
and 1 (scaffold and core runtime + first workflow + eval harness) are
**complete**. Phases 2–7 are designed and largely implemented in the
v0.7.0 line under the project's prior name (Ara). Phases 8–20 are
**designed for the v2 line (Polaris)** in
[`POLARIS_V2_PLAN.md`](../../POLARIS_V2_PLAN.md). Phases 21–27 are
**designed for the v2.1 line (source federation)** in
[`POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`](../../POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md).
Each phase has one focused page in this directory.

The roadmap is *deliberately specific* about what's in scope per
phase, so it doubles as a contract: when a phase is shipped, every
deliverable below has to be true.

## Snapshot

| Phase | Theme                                                    | Status      |
|-------|----------------------------------------------------------|-------------|
| P0    | Scaffold (workspace, packages, MkDocs, ADRs)             | done        |
| P1    | Core runtime + first lit-survey + eval harness           | done        |
| P2    | ML domain shell + experiment lifecycle                   | done        |
| P3    | Writing + submission workflows                           | done        |
| P4    | Pre-research (idea triage + program init)                | done        |
| P5    | Post-acceptance (review-response + camera-ready)         | done        |
| P6    | Other domains (biomed, math, physics, social, eng)       | done        |
| P7    | Daemon, self-evolution, ResearchOps                      | done        |
| P8    | MEMTIER tiered memory upgrade                            | designed    |
| P9    | Ctx2Skill adversarial self-play skill construction       | designed    |
| P10   | HeavySkill inner skill + RLVR pipeline                   | designed    |
| P11   | Feynman Verifier subagent (citation-level integrity gate)| designed    |
| P12   | Paper2Agent ingestion (paper → MCP server)               | designed    |
| P13   | Cost discipline (zero-cost monitoring + minimal toolset) | designed    |
| P14   | Surfaces + Gateway (DeerFlow 2.0 patterns)               | designed    |
| P15   | CrewAI Flows for compliance-heavy workflows              | designed    |
| P16   | Ralph fresh-context loop for coding subtasks             | designed    |
| P17   | Memento case-bank with soft-Q retrieval                  | designed    |
| P18   | Tree-search inner skills (ToT / LATS)                    | designed    |
| P19   | Knowledge-graph substrate for cross-program memory       | designed    |
| P20   | Temporal as durable execution substrate                  | designed    |
| P21   | Source federation backbone (9 Tier-1 MCP servers)        | designed    |
| P22   | Citation graph substrate (OpenAlex + S2 backbone)        | designed    |
| P23   | Continual ingestion (watch-lists in the daemon)          | designed    |
| P24   | Trust tiering + retraction watch                         | designed    |
| P25   | Cross-source triangulation verifier                      | designed    |
| P26   | Domain-aware retrieval routing                           | designed    |
| P27   | Author + lab memory (ORCID / ROR / Funder)               | designed    |

## Invariants kept across all phases

These do not change as the system grows; they are part of Polaris's
identity (see [SOUL.md](../../SOUL.md)):

1. **Cross-model adversarial pair** (ADR-002, block 02). Executor and
   reviewer must come from different families. Bypass requires explicit
   `allow_self_review=True` and is rejected by daemon mode. P11 extends
   this to *three* families (Executor / Reviewer / Verifier) for any
   externalisable artefact.
2. **Provenance for every claim** (block 06). ClaimGate (block 08)
   refuses to release a claim without a row in the ledger. P11's
   Verifier additionally enforces that every claim has a *verifiably-
   supporting source* (URL or it didn't happen).
3. **Bright-line gates always escalate** (block 14). Even in `yolo`
   mode and even from the autonomous daemon, publish / mass-email /
   delete-primary / large-run actions require human-in-the-loop. The
   v2 phases add new bright lines (memory-wipe, retrieval-disabled,
   cost-cieling, channel-invite, public-deploy, …) but never *remove*
   existing ones.
4. **Skills are markdown-first** (ADR-005, block 09). A reader can
   audit any skill without launching the runtime. P9 (Ctx2Skill) and
   P10 (HeavySkill) preserve this — every constructed or trained skill
   is first a `SKILL.md` file.
5. **Reproducibility ledger** (block 12). Every emitted artifact has a
   recipe — model versions, code commit, dataset hash, env. P10's
   RLVR fine-tunes and P12's Paper2Agent-generated MCP servers extend
   the ledger schema rather than bypassing it.
6. **Files are the durable substrate** (added in v2; from
   [`/docs/157-may-2026-synthesis-memory-and-skills.md`](../../../docs/157-may-2026-synthesis-memory-and-skills.md)).
   Anything that must persist beyond a single agent turn lives on
   disk, not in context. MEMTIER's episodic JSONL, the case bank,
   the Provenance Ledger, the Reproducibility manifests, and Ralph-
   mode's `progress.txt` / `prd.json` all enforce this discipline.

## Phase pages

### v1 line — completed in Ara v0.7.0

- [Phase 2 — ML domain + experiments](p2-ml-domain.md)
- [Phase 3 — Writing + submission](p3-writing-submission.md)
- [Phase 4 — Pre-research](p4-pre-research.md)
- [Phase 5 — Post-acceptance](p5-post-acceptance.md)
- [Phase 6 — Other domains](p6-other-domains.md)
- [Phase 7 — Daemon, self-evolution, ResearchOps](p7-daemon.md)

### v2 line — designed for Polaris v0.8.0+

- [Phase 8 — MEMTIER tiered memory upgrade](p8-memtier-memory-upgrade.md)
- [Phase 9 — Ctx2Skill self-play](p9-ctx2skill-self-play.md)
- [Phase 10 — HeavySkill + RLVR](p10-heavyskill-rlvr.md)
- [Phase 11 — Feynman Verifier subagent](p11-feynman-verifier.md)
- [Phase 12 — Paper2Agent ingestion](p12-paper2agent-ingest.md)
- [Phase 13 — Cost discipline](p13-cost-discipline.md)
- [Phase 14 — Surfaces + Gateway](p14-surfaces-and-gateway.md)
- [Phase 15 — CrewAI Flows](p15-crewai-flows.md)
- [Phase 16 — Ralph fresh-context loop](p16-ralph-fresh-context.md)
- [Phase 17 — Memento case-bank](p17-memento-case-bank.md)
- [Phase 18 — Tree-search inner skills](p18-tree-search-thinking.md)
- [Phase 19 — Knowledge-graph substrate](p19-knowledge-graph-substrate.md)
- [Phase 20 — Temporal durable execution](p20-temporal-durable-execution.md)

### v2.1 line — source federation supplement

- [Phase 21 — Source federation backbone](p21-source-federation.md)
- [Phase 22 — Citation graph substrate](p22-citation-graph-substrate.md)
- [Phase 23 — Continual ingestion](p23-continual-ingestion.md)
- [Phase 24 — Trust tiering and retraction watch](p24-trust-tiering-retractions.md)
- [Phase 25 — Cross-source triangulation verifier](p25-cross-source-triangulation.md)
- [Phase 26 — Domain-aware retrieval routing](p26-domain-aware-routing.md)
- [Phase 27 — Author and lab memory](p27-author-lab-memory.md)

## How phases compose

Each phase is *additive*. P2 added an ML domain shell and the
experiment lifecycle without touching the lit-survey workflow shipped
in P1. P3 added writing on top, again non-destructive. P7 — the
daemon — only *orchestrates* what the earlier phases already ship; it
does not introduce new bright lines or new skill formats.

The v2 phases (P8–P20) preserve this discipline:

- **P8 (MEMTIER)** is a substrate layer; existing memory primitives
  (ReasoningBank, Program Graph) become upper-tier indices on top of
  it.
- **P9 (Ctx2Skill)** complements the existing P7 `auto_creator`
  rather than replacing it. Both feed `BL-PROMOTE-SKILL`.
- **P10 (HeavySkill)** is an inner skill activated when current
  skills declare hard reasoning is needed; existing skills don't
  change.
- **P11 (Verifier)** adds a hop to existing workflows; the Reviewer
  doesn't move.
- **P12 (Paper2Agent)** is a new package that *produces* MCP servers
  the existing `polaris-mcp` adapter consumes — no breaking change.
- **P13 (cost discipline)** is orthogonal to the daemon's outer
  scheduling.
- **P14 (surfaces)** is two new packages alongside the CLI.
- **P15 (Flows)** rewrites compliance-heavy skills as Flows; existing
  Crew-style skills are unchanged.
- **P16 (Ralph)** is opt-in per skill via `supports_ralph_mode: true`
  in `SKILL.md` frontmatter.
- **P17 (case bank)** lives below ReasoningBank in the memory
  hierarchy.
- **P18 (tree search)** is opt-in per programme.
- **P19 (KG substrate)** is async-populated by the consolidation
  daemon; the existing program graph continues per-programme.
- **P20 (Temporal)** is opt-in per programme; short programmes still
  use the existing daemon.
- **P21 (federation)** turns block 17 from a stub into the real
  federation router; existing skills with injected corpora keep
  working unchanged (`source_kind="injected"`).
- **P22 (citation graph)** is a read-mostly substrate joined to the
  Program Graph by canonical id; it does not modify upstream sources.
- **P23 (continual ingestion)** adds one daemon idle policy
  (`bibliography_watch`); existing policies are unaffected.
- **P24 (trust tiering)** extends ClaimGate (block 08) with a
  retraction-refusal rule; existing claims with `trust_tier=legacy`
  ship under the prior policy until re-verified.
- **P25 (triangulation)** sits *between* P11's existing single-source
  pass and the LLM judge — it does not replace either.
- **P26 (domain-aware routing)** is purely a re-ranking on top of P21;
  no new fetch path.
- **P27 (author/lab memory)** lives in `polaris-graph` alongside the
  citation graph; ORCID sync is consent-gated.

## How to size a phase

We use three signs that a phase is *too big*:

- **More than ~6 weeks of focused engineering work**. Bigger than that
  and we lose the rhythm of "one phase, one set of skills, one set of
  evals, one release notes section".
- **More than one ADR-level decision**. New ADRs deserve their own
  pause + brainstorming session before implementation.
- **More than three new bright lines**. Bright lines are sticky; we
  add them sparingly and never silently.

If a planned phase trips two of these signs, it gets split. P8
splits into P8.0 / P8.1 / P8.2 (architecture, attribution, dense
retrieval); P10 splits into P10.0 / P10.1 (workflow + skill, RLVR
fine-tune).

## Critical path for v2.0

Of the 13 v2 phases, the *critical path* for the Polaris v2.0
release is:

1. **P8 (MEMTIER)** — substrate-level prerequisite for most other
   phases.
2. **P11 (Verifier)** — defining discipline of v2.
3. **P12 (Paper2Agent)** — flagship new capability.
4. **P13 (cost discipline)** — operational viability.
5. **P14 (Surfaces + Gateway)** — adoption surface.

These five ship in v2.0 (~6 months small-team pace). P9 / P10 / P15 /
P16 / P17 / P18 / P19 / P20 ship across v2.1+ patches.

See [`POLARIS_V2_PLAN.md`](../../POLARIS_V2_PLAN.md) §5 for full
sequencing diagram and §7 for v2.0 release criteria.

## Critical path for v2.1

The v2.1 line layers source federation on top of v2. Critical path:

1. **P21 (federation backbone)** — load-bearing; nothing else in
   v2.1 ships without it.
2. **P22 (citation graph)** — substrate the rest navigates.
3. **P25 (triangulation verifier)** — the discipline that earns the
   v2.1 trust labels.

P23 / P24 / P26 / P27 parallelise once P21 is stable. See
[`POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`](../../POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md)
§5 for the full Gantt and §7 for v2.1 release criteria.
