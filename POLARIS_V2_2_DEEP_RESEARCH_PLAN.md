# POLARIS — v2.2 Deep-Research Roadmap (Tier-0)

> **Living-knowledge supplement to `POLARIS_V2_PLAN.md` and
> `POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`.** Adds phases **P28–P32**
> covering everything the v2 / v2.1 plans punted on the *agent surface*
> side: heartbeat scheduling, two-axis evidence gating, the OpenScholar
> federation source, public-leaderboard evaluation, and tournament-Elo
> hypothesis orchestration.
>
> Read alongside [`POLARIS_V2_PLAN.md`](POLARIS_V2_PLAN.md) (P8–P20),
> [`POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`](POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md)
> (P21–P27), [`SOUL.md`](SOUL.md), and the synthesis chapter
> [`docs/172-polaris-2026-deep-research-roadmap`](../../docs/172-polaris-2026-deep-research-roadmap.md).
> Every phase below preserves the v1 / v2 / v2.1 discipline (cross-model
> adversarial pair, structural provenance, bright-line gates,
> reproducibility) **verbatim**.

---

## §0 — Why this supplement

The v2 plan ships substrate; v2.1 ships sources. Neither updates
Polaris's *agent surface* against the May-2026 wave of deep-research
work. The synthesis at
[`docs/172`](../../docs/172-polaris-2026-deep-research-roadmap.md)
identifies five mechanical gaps Polaris is behind on:

| Gap | Closed by |
|---|---|
| 1. Prompted, not RL-trained executor | **v2.4** (Search-R1 / Tongyi GRPO recipe) |
| 2. Single-threaded, not tree-searched | **v2.3** (Sakana experiment manager + Tongyi IterResearch Heavy) |
| 3. Flat-markdown Wiki, not typed mind-map | **v2.3** (Co-STORM mind-map port) |
| 4. Opportunistic idle modes, not heartbeat-scheduled | **v2.2 P28** ← *this plan* |
| 5. One-axis evidence gate, not two-axis | **v2.2 P29** ← *this plan* |

v2.2 is the **gate-surface tier**: cheap, structural, gate-side
hardening that does not depend on retraining. P28–P32 sequence the
days-1-14 picks; v2.3 (next plan) sequences the days-15-45 picks; v2.4
(deferred) sequences the training-surface work that closes Gap 1.

### Position in the May-2026 landscape

| What others ship | What Polaris v2.2 must match |
|---|---|
| CORAL → heartbeat-scheduled multi-agent loops | A heartbeat scheduler over Polaris's existing idle modes — Reflection / Consolidation / Redirection cycles fire on a clock, not on queue-empty |
| CiteGuard → retrieval-grounded citation attribution alignment | A second-axis gate that scores evidence rows for *attribution alignment*, not just existence |
| Contradiction-to-Consensus → claim-and-negation across federated sources | A third gate that surfaces inter-source disagreement as a confidence signal feeding ClaimGate |
| OpenScholar → 45M-paper open datastore + retriever (Nature 2026) | A T1-grade federation source with provenance-bound passage retrieval |
| LangChain `open_deep_research` → 100-task PhD bench + RACE rubric | The same bench wired into `polaris-evals` as nightly CI |
| Google Co-Scientist → Generate / Debate / Tournament-Evolve with Elo | Generalise Polaris's adversarial pair to a population with Elo over candidate hypotheses |
| JMIR 2026 → audit shows AI tools cite retracted papers without warning | Promote `RED-RETRACTED` from a tier label to a hard precondition on every fetch |

### Identity — what does NOT change

The nine v2 / v2.1 invariants (`POLARIS_V2_PLAN.md` §1 +
`POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md` §0) carry forward unchanged.
v2.2 adds three more, scoped to the agent surface:

10. **Every long-running cycle has a heartbeat.** Reflection /
    Consolidation / Redirection are scheduled, not opportunistic. A
    daemon with a queue full of work still pauses at heartbeat
    boundaries to record what it learned and prune dead branches.
11. **Every claim passes both attribution and triangulation gates.**
    ClaimGate's "evidence row exists" check composes with
    AttributionAlignmentGate (does the row support *this* sentence) and
    TriangulationGate (do other sources agree). Three gates AND-compose;
    one fails, claim rejected.
12. **Every fetched DOI is retraction-checked at ingest, not at use.**
    `RED-RETRACTED` is a precondition, not a label. Retracted artefacts
    never enter `~/.polaris/cache/` without an explicit override gate.

---

## §1 — Architecture (how this slots in)

v2.2 extends two existing packages and adds one. No v1 / v2 / v2.1
invariant changes.

```mermaid
flowchart TB
    Loop["Agent loop (block 01)"]

    subgraph Heart["Heartbeat scheduler (P28)"]
        Beat["Heartbeat clock<br/>(reflection_every / consolidation_every / redirection_every)"]
        Reflect["Reflection cycle<br/>→ ReasoningBank.note()"]
        Consol["Consolidation cycle<br/>→ auto_creator.consolidate()"]
        Redir["Redirection cycle<br/>→ backlog.repivot()"]
    end

    subgraph Gates["Two-axis evidence gates (P29)"]
        CG["ClaimGate (existing)"]
        AAG["AttributionAlignmentGate<br/>(new — CiteGuard-style)"]
        TG["TriangulationGate<br/>(new — C2C-style)"]
        RR["RED-RETRACTED precondition<br/>(promoted from label to gate)"]
    end

    subgraph OS["OpenScholar source (P30)"]
        OSR["polaris-mcp/sources/openscholar.py<br/>45M-paper datastore + retriever"]
    end

    subgraph Eval["Deep Research Bench eval (P31)"]
        DRB["polaris-evals/benchmarks/deep_research_bench/<br/>RACE + FACT scoring; nightly CI"]
    end

    subgraph Tour["Tournament + Elo (P32)"]
        Pool["Hypothesis pool<br/>(arena over candidate claims)"]
        Elo["Elo updates<br/>after pairwise debate"]
        Bridge["BL gates use Elo + evidence_count<br/>as thresholds"]
    end

    Loop -.beat.-> Beat
    Beat --> Reflect --> Loop
    Beat --> Consol --> Loop
    Beat --> Redir --> Loop

    Loop --> CG
    CG --> AAG
    AAG --> TG
    TG --> Loop

    OSR -.feeds.-> CG
    RR -.precondition.-> OSR

    Loop -.nightly.-> DRB

    Loop --> Pool --> Elo --> Bridge --> Loop

    classDef new fill:#ffe0b2,stroke:#e65100,stroke-width:2px
    classDef ext fill:#fff3e0,stroke:#ef6c00
    classDef existing fill:#e8f5e9,stroke:#2e7d32
    class Heart,Gates,OS,Eval,Tour new
    class Loop,CG existing
```

### Package map (deltas vs v1 / v2 / v2.1)

| Package | Status |
|---|---|
| `polaris-daemon` | **Heavy expansion (P28)** — adds `heartbeat.py` scheduler that fires Reflection / Consolidation / Redirection cycles on a clock |
| `polaris-core/permissions/gates` | **Extended (P29)** — adds `attribution.py` (CiteGuard-style) and `triangulation.py` (Contradiction-to-Consensus); ClaimGate composition becomes 3-gate AND |
| `polaris-mcp` | **Extended (P29 + P30)** — `retraction.py` precondition wrapper + new `sources/openscholar.py` |
| `polaris-trust` | **Extended (P29)** — `RED-RETRACTED` becomes a hard precondition; trust-tier-from-OpenScholar mapping |
| `polaris-evals` | **Extended (P31)** — `benchmarks/deep_research_bench/` harness + RACE judge + FACT scorer |
| `polaris-core/orchestration` | **NEW (P32)** — `tournament.py` + `elo.py`; bright-line gate thresholds become Elo+evidence-count tuples |
| `polaris-skills` | New skills: `heartbeat-reflect`, `heartbeat-consolidate`, `heartbeat-redirect`, `tournament-debate` |

---

## §2 — Phases P28 through P32

Each phase below follows the V2-plan format: **why now**, **source
artefact** (citation), **concrete deliverables** (file paths + code
shape), **bright-line gates added**, **success criteria**.

### P28 — Heartbeat scheduler (CORAL-style)

**Why now.** Polaris's `IdlePolicy` enum (`SLEEP / HOUSEKEEPING /
SELF_EVOLVE`) only fires when the queue is empty. CORAL shows that
long-running agents need *interruption*, not just orchestration: a
heartbeat that periodically forces Reflection / Consolidation /
Redirection beats fixed evolutionary search 3-10× with fewer evals.
This is the closest paper to Polaris's existing design philosophy and
the cheapest structural lift on the entire roadmap.

**Source artefacts.** CORAL — Heartbeat-based long-running multi-agent
evolution. arXiv:2604.01658 (Apr 2026). Synthesis:
[docs/172 §3 Gap 4](../../docs/172-polaris-2026-deep-research-roadmap.md).

**Concrete deliverables.**

```text
packages/polaris-daemon/src/polaris_daemon/
  heartbeat.py               # NEW — Heartbeat clock + cycle dispatch
                             # class Heartbeat:
                             #   reflection_every: timedelta
                             #   consolidation_every: timedelta
                             #   redirection_every: timedelta
                             #   reflection_cb / consolidation_cb / redirection_cb
                             #   .due_cycles(now) -> list[CycleKind]
                             #   .mark_fired(kind, now)
  daemon.py                  # EXTEND — Daemon.tick() consults Heartbeat
                             # before pop_next; fires due cycles in
                             # priority order (Redirection > Reflection >
                             # Consolidation), emitting HIR events
  cycles.py                  # NEW — typed CycleKind enum; CycleResult
                             # dataclass with notes/created_skills/pivot

packages/polaris-skills/src/polaris_skills/
  heartbeat/
    reflect.py               # NEW skill — Reflection cycle implementation
                             # writes to ReasoningBank.note()
    consolidate.py           # NEW skill — wraps auto_creator.consolidate()
                             # so Consolidation is the auto-creator entry
                             # point, not a side effect of idle ticks
    redirect.py              # NEW skill — when no improvement over N
                             # heartbeats, repivot the backlog

packages/polaris-cli/src/polaris_cli/commands/
  daemon.py                  # EXTEND — `polaris daemon heartbeat status`
                             # / `--heartbeat-only` flags
```

**Polaris-specific design choices.**

1. **Heartbeat is orthogonal to IdlePolicy.** A queue-full daemon still
   honours heartbeats; cycle dispatch happens *before* `pop_next`. The
   existing IdlePolicy stays for queue-empty fallback.
2. **Default cadences.** `reflection_every=10min`,
   `consolidation_every=1h`, `redirection_every=4h`. Configurable per
   program in `~/.polaris/programs/<id>/heartbeat.toml`.
3. **HIR events are first-class.** Every cycle emits
   `HEARTBEAT_REFLECT_START / END`, `HEARTBEAT_CONSOLIDATE_*`,
   `HEARTBEAT_REDIRECT_*` so observability and replay still hold.
4. **Auto_creator becomes a Consolidation hook.** The existing
   self-evolve path is preserved as a deprecation shim — IdlePolicy.
   SELF_EVOLVE now delegates to `polaris_skills.heartbeat.consolidate`,
   not a private cron.

**Bright-line gates added.**

```
BL-HEARTBEAT-REDIRECT     A Redirection cycle that pivots the backlog by
                          more than N program-graph nodes requires HITL
                          (default N=3). Prevents runaway redirection.
BL-HEARTBEAT-COST         Heartbeat cycles count against the program's
                          cost envelope; a cycle that would push spend
                          past BL-SPEND-OVER threshold is skipped with a
                          logged event.
```

**Success criteria.**

- Daemon `tick()` emits a Reflection HIR event within
  `reflection_every` ± 30s, regardless of queue depth.
- Auto_creator calls flow through `heartbeat.consolidate` not the old
  idle-tick path; existing 469 polaris tests pass.
- Per-program heartbeat config in TOML loads cleanly; defaults apply
  when missing.
- New `test_heartbeat.py` suite covers: due-cycle detection, priority
  ordering, BL gate trips, cost-envelope skip.

**Effort.** ~1 week. The scheduler is small; the integration is the
work.

---

### P29 — Two-axis evidence gates (CiteGuard + Contradiction-to-Consensus)

**Why now.** ClaimGate today asks "is there an evidence row?" The
2025-2026 literature has converged on *two further* axes: attribution
alignment (CiteGuard) and inter-source agreement (C2C). JMIR 2026
empirically shows that retraction-awareness must be retrieval-side,
not LLM-prompt — major AI tools cite retracted papers even when
explicitly asked.

**Source artefacts.**
- CiteGuard — Faithful citation attribution. arXiv:2510.17853 (v4 Apr 2026).
- Contradiction-to-Consensus — Dual-perspective multi-source verification. arXiv:2602.18693 (Feb 2026).
- JMIR 2026 — AI tools cite retracted literature. JMIR 28:e88766.

**Concrete deliverables.**

```text
packages/polaris-core/src/polaris_core/permissions/gates/
  attribution.py             # NEW — AttributionAlignmentGate
                             # .evaluate(claim_sentence, evidence_row,
                             #            alternative_pool) ->
                             #   (ok, score, alternatives_considered)
                             # Algorithm: retrieval-grounded, not LLM-judge.
                             # Returns ok=False when the cited row's
                             # semantic alignment falls below threshold
                             # AND a stronger alternative exists in the
                             # retrieved set.
  triangulation.py           # NEW — TriangulationGate
                             # .evaluate(claim, evidence_rows) ->
                             #   (ok, agreement_score, disagreement_set)
                             # Retrieves evidence for claim AND its
                             # negation across federated sources;
                             # disagreement_set is the inter-source delta.
  composition.py             # NEW — gate_chain(claim, ev) =
                             #   ClaimGate AND AttributionAlignmentGate
                             #   AND TriangulationGate
                             # Short-circuits on first failure; emits HIR
                             # PERMISSION_DECISION rows with which gate
                             # tripped.

packages/polaris-mcp/src/polaris_mcp/
  retraction.py              # NEW — RetractionPrecondition wrapper
                             # cross-checks every fetched DOI / arxiv_id
                             # / OpenAlex id against the local
                             # Retraction-Watch index BEFORE the fetched
                             # body is hashed into the cache. Refuses to
                             # write a cache entry for retracted works.
                             # Refresh: weekly cron via heartbeat.
                             # Local index path:
                             #   ~/.polaris/trust/retractions.jsonl

packages/polaris-trust/src/polaris_trust/
  red_retracted.py           # NEW — RED-RETRACTED becomes a hard
                             # precondition. Existing T1/T2/T3 path
                             # unchanged.
```

**Polaris-specific design choices.**

1. **No LLM-as-judge for attribution.** CiteGuard's measured insight is
   that GPT-4o-as-judge gets 16-17% recall; retrieval-grounded
   validation hits 68.1% (human ceiling 69.2%). Polaris implements the
   retrieval-grounded version; LLM-as-judge is a fallback only.
2. **Triangulation respects trust tiers.** When summing the agreement
   vote, T1 votes count more than T2 which count more than T3; RED-tier
   never enters the vote. This composes with v2.1's tier system.
3. **Three-gate AND, with explicit short-circuit.** The order is fixed:
   ClaimGate → Attribution → Triangulation. Each gate's pass/fail row
   lands in the provenance ledger so failures are auditable.
4. **Retraction is a precondition.** A retracted DOI cannot enter the
   cache without an explicit `--include-retracted` flag passed through
   the bridge with HITL approval (rare research-on-retractions case).

**Bright-line gates added.**

```
BL-CITE-ATTRIBUTION       A claim citing a row whose AttributionAlignment
                          score falls below 0.5 AND has a higher-scoring
                          alternative is rejected. Override requires HITL.
BL-CITE-TRIANGULATION     A claim with inter-source agreement < 0.5
                          across the federated set is held as
                          "contested" — the rendered draft surfaces the
                          disagreement explicitly via TTD-DR-style patch
                          flag (P31 placeholder; v2.3 wires the writer).
BL-RETRACTED-FETCH        Fetching a known-retracted DOI requires HITL
                          and the program-level `research-on-retractions`
                          allowlist tag.
```

**Success criteria.**

- AttributionAlignmentGate passes the CiteGuard CiteME benchmark at
  ≥ 60% recall on Polaris's own held-out fixture.
- TriangulationGate raises disagreement events on a planted contradiction
  test set (zero false negatives on a 50-claim oracle).
- RetractionPrecondition refuses 100% of a planted retracted-DOI batch
  on a fresh cache.
- Three-gate AND short-circuits correctly; all 469 polaris tests pass.

**Effort.** ~1.5 weeks. The Triangulation pipeline is the bulk.

---

### P30 — OpenScholar T1 federation source

**Why now.** Polaris's v2.1 federation surface (P21–P22) covers OpenAlex
+ Semantic Scholar + arXiv + Crossref + PubMed but not a *passage-level
retrievable corpus*. OpenScholar (AI2/UW, *Nature* Feb 2026) ships a
45M-open-access-paper datastore + a custom retriever + a Nature-grade
self-feedback loop where every claim is supported by a retrieved
passage. Specialised 8B model ties human citation accuracy while
GPT-4o hallucinates citations 78-90% of the time.

**Source artefacts.** OpenScholar. arXiv:2411.14199 + *Nature* Feb 2026
publication. Datastore + retriever + model: open-sourced under MIT.

**Concrete deliverables.**

```text
packages/polaris-mcp/src/polaris_mcp/
  sources/
    openscholar.py           # NEW — OpenScholarSource MCP server
                             # endpoints:
                             #   /search                — passage retrieval
                             #   /paper/{id}            — paper-level meta
                             #   /paper/{id}/passages   — chunked text
                             # auth: HF token (datastore is HF-hosted)
                             # cache: hash-addressed under ~/.polaris/cache/
                             # rate limit: per-source quota in registry.py

packages/polaris-trust/src/polaris_trust/
  source_tiers.py            # EXTEND — OpenScholar passages default to
                             # T1-PEER-REVIEWED if the source paper is
                             # in PubMed-indexed venues; T2-PREPRINT
                             # otherwise. Re-evaluated on each fetch.

packages/polaris-skills/src/polaris_skills/
  retrieval/
    openscholar_walk.py      # NEW skill — OpenScholar passage walk over
                             # an evidence-spec; produces a passage-level
                             # Evidence row stack with citations.
                             # composes with v2.1 lit-search-multi.
```

**Polaris-specific design choices.**

1. **Passage-level evidence is the default unit.** OpenScholar returns
   passages, not papers. Polaris's Evidence row gains a
   `passage_offset` field; the upgrade is backwards-compatible (offset
   is optional).
2. **Tier resolution at fetch time.** A passage from a PubMed-indexed
   venue is T1; from bioRxiv is T2; from a preprint with no venue is
   T2; from a retracted source is RED (refused per P29 retraction
   precondition).
3. **No mixing without P25 triangulation.** OpenScholar passages count
   as one source-kind; cross-source mixing follows v2.1 P25.
4. **Self-feedback loop is v2.3.** OpenScholar's iterative writer is a
   TTD-DR-shaped pattern; v2.2 ships only the source, v2.3 wraps the
   writer.

**Bright-line gates added.**

```
BL-OPENSCHOLAR-LICENCE    Only fetch passages whose source paper carries
                          an open-access licence per OpenScholar's own
                          metadata field. Closed-access passages are
                          refused even if technically retrievable.
```

**Success criteria.**

- `polaris-mcp/sources/openscholar.py` ships and is selectable via
  `polaris mcp add openscholar`.
- A regression test fetches a known passage by paper-id and verifies the
  tier assignment.
- The OpenScholar source registers cleanly with the v2.1 source router
  and respects the per-source budget envelope.

**Effort.** ~1 week.

---

### P31 — Deep Research Bench nightly CI

**Why now.** `polaris-evals` ships internal evals (faithfulness,
claim-coverage, cross-model invariant) but Polaris has no public
PhD-level benchmark in its loop. Deep Research Bench (Tsinghua,
arXiv:2506.11763) is the closest external mirror of
`run_program_evals()`: 100 tasks × 22 fields, RACE rubric (judge-driven,
dynamic-weight) + FACT axis (citation trustworthiness + factual
abundance). Public live leaderboard. The FACT axis is Polaris's home
court — trust-tier metadata gives Polaris a real edge that frontier-
model deep-research products cannot replicate without a comparable
trust layer.

**Source artefacts.** DeepResearch Bench — site:
https://deepresearch-bench.github.io/, paper: arXiv:2506.11763, harness:
LangChain `open_deep_research`.

**Concrete deliverables.**

```text
packages/polaris-evals/src/polaris_evals/
  benchmarks/
    deep_research_bench/
      __init__.py
      tasks.py               # NEW — 100-task spec loader
                             # Reads tasks from the public release
                             # (HF dataset or local mirror).
      race_judge.py          # NEW — RACE rubric judge
                             # Uses Polaris's existing cross-family
                             # reviewer to score reports against the
                             # dynamic-weight rubric.
      fact_scorer.py          # NEW — FACT axis: citation
                             # trustworthiness + factual abundance.
                             # Reuses `polaris-evals.faithfulness` and
                             # `polaris-trust.tier` to assemble FACT.
      runner.py              # NEW — `run_deep_research_bench(daemon)`
                             # iterates tasks, dispatches via the
                             # research-lit + draft-preprint skill chain
                             # under a per-task budget envelope.
      harness.py             # NEW — emits per-task JSONL with score +
                             # provenance row pointer; uploads to a
                             # `~/.polaris/evals/drb/<run-id>/` tree.
      cli.py                 # NEW — `polaris evals drb run|status|publish`

.github/workflows/
  deep_research_bench.yml    # NEW — nightly CI invokes runner with a
                             # randomised 10-task subsample (cost cap)
                             # and posts the score back to GitHub
                             # Actions summary.
```

**Polaris-specific design choices.**

1. **Subsample by default.** A full 100-task run is expensive; nightly
   CI runs a stratified 10-task subsample (one per field bucket where
   possible). Full runs are weekly + on-demand.
2. **RACE judge uses Polaris's reviewer family.** This is the *cross-
   model* invariant — the judge belongs to a different family from
   whatever generated the report. ADR-002 carries forward.
3. **FACT axis composes with existing eval.** The FACT scorer is
   implemented as a thin wrapper over `polaris-evals.faithfulness` +
   trust-tier scoring; no duplication.
4. **Submission optionality.** v2.2 runs the bench; submission to the
   public leaderboard waits for v2.3 (when the tournament + tree-search
   architecture should produce a credible top-line score).

**Bright-line gates added.**

```
BL-EVAL-LEAK              Bench task corpora cannot enter the program
                          graph as evidence rows. Eval inputs and
                          research evidence inputs share the cache
                          surface but are tagged with `purpose=eval`
                          to prevent accidental ingestion.
```

**Success criteria.**

- Nightly CI run completes within budget; per-task scores land in
  `~/.polaris/evals/drb/<run-id>/`.
- RACE + FACT scores reproducibly compute on a frozen task fixture.
- A regression suite checks that a deliberately-hallucinated report
  scores lower on FACT than a citation-faithful one.
- The bench harness composes with P28 heartbeats — a Consolidation
  cycle can read recent eval scores to refine skill candidates.

**Effort.** ~1.5 weeks.

---

### P32 — Tournament + Elo over hypotheses (Co-Scientist-style)

**Why now.** Polaris's cross-family adversarial *pair* is one of the
strongest disciplines in the codebase, but it's still a pair. Google's
AI Co-Scientist (arXiv:2502.18864) shows that hypothesis quality scales
with test-time compute when generation is structured as Generate →
Debate → Tournament-Evolve over a *population* with Elo ranking. Six
asynchronous specialists (Generation, Reflection, Ranking, Evolution,
Proximity, Meta-review) operate over shared memory; pairwise scientific
debates feed an Elo tournament; survivors are mutated. Wet-lab
validation closed the loop in AML drug repurposing and liver-fibrosis
epigenetics.

**Source artefacts.** Towards an AI Co-Scientist — arXiv:2502.18864
(Google DeepMind / Google Research, Feb 2025).

**Concrete deliverables.**

```text
packages/polaris-core/src/polaris_core/orchestration/
  __init__.py
  tournament.py              # NEW — HypothesisPool + pairwise Debate
                             # state machine. Pool entries:
                             #   (hypothesis_id, claim, evidence_set,
                             #    elo, generation, ancestor_id)
  elo.py                     # NEW — standard Elo update with K=24
                             # (configurable); persisted as JSONL ledger.
  debate.py                  # NEW — Debate(a, b) returns a winner
                             # via the cross-family reviewer; the
                             # losing entry's failure row enters the
                             # provenance ledger.
  evolution.py               # NEW — Evolution agent reads top-Elo
                             # entries and proposes mutations
                             # (generalise / specialise / cross-pollinate
                             # with neighbour-Elo entries).
  proximity.py               # NEW — Proximity agent clusters the pool
                             # so the Tournament debates near-neighbours
                             # rather than wasting compute on far pairs.
  meta_review.py             # NEW — Meta-review agent surfaces the
                             # current top-Elo entry to HITL when its
                             # Elo crosses BL-* thresholds.

packages/polaris-core/src/polaris_core/permissions/
  thresholds.py              # EXTEND — bright-line gates accept
                             # tuples (elo_min, evidence_count_min)
                             # instead of single-pass checks. Each
                             # existing BL is rewritten as
                             # (None, None) defaults preserving v1
                             # behaviour exactly.
```

**Polaris-specific design choices.**

1. **The cross-family pair is preserved.** The pair is what the
   Debate uses internally; the Tournament adds a *population*, not a
   different debate mechanism. ADR-002 carries forward.
2. **Elo persists.** Every Debate writes (winner, loser, Elo deltas) to
   `~/.polaris/programs/<id>/tournament.jsonl`. Replay reconstructs
   the ranking deterministically.
3. **BL gates become threshold tuples.** PHIGate / IRBApprovalGate /
   EmbargoGate previously fired on first match; v2.2 lets a program
   declare `(elo_min=1200, evidence_count_min=3)` so wet-lab gates fire
   only on hypotheses that won at least N debates AND carry N evidence
   rows. Default tuples preserve v1 behaviour.
4. **Meta-review is the HITL surface.** When the top entry's Elo is
   stable for K heartbeats, Meta-review surfaces it for human review;
   the human's verdict updates Elo by a configurable bonus.

**Bright-line gates added.**

```
BL-TOURNAMENT-PROMOTE     A hypothesis cannot graduate from the tournament
                          to a wet-lab / submission gate without crossing
                          its program's (elo_min, evidence_count_min)
                          tuple AND a Meta-review-surfaced HITL approval.
BL-TOURNAMENT-COST        Tournament Debates count against the program's
                          cost envelope; a Debate that would push spend
                          past BL-SPEND-OVER threshold is queued, not run.
```

**Success criteria.**

- A 12-hypothesis tournament completes inside a budget envelope and
  produces a deterministic Elo ledger.
- BL-* threshold tuples function on a planted-hypothesis suite; default
  tuples preserve all 469 existing polaris tests.
- Evolution agent's mutated hypotheses re-enter the pool with parent-id
  recorded; lineage is queryable.
- A regression test verifies that the cross-family invariant holds
  across every Debate (winner.family != loser.family is impossible —
  the families are the *judges*, not the entries; the test asserts
  judge.family != extractor.family across all rows).

**Effort.** ~2 weeks. The orchestration is straightforward; the BL-
gate threshold-tuple migration is the conservative bulk.

---

## §3 — Cross-cutting invariants

### Invariants preserved verbatim from v1 / v2 / v2.1

(See `POLARIS_V2_PLAN.md` §1 and `POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`
§0; not duplicated here.)

### New invariants introduced by v2.2

10. **Heartbeat is orthogonal to queue state.** Cycle dispatch happens
    *before* `pop_next`. A queue-full daemon still honours heartbeats.
11. **Three-gate AND.** Every claim passes ClaimGate AND
    AttributionAlignmentGate AND TriangulationGate; any one failure
    rejects the claim and writes a typed failure row.
12. **Retraction is a precondition.** A retracted DOI cannot enter
    `~/.polaris/cache/` without an explicit `--include-retracted`
    HITL-gated override.

---

## §4 — Sequencing and waves

| Wave | Phases | Effort | Dependencies |
|---|---|---|---|
| **W0** | P28 Heartbeat scheduler | ~1 week | None |
| **W0** | P29 Two-axis evidence gates | ~1.5 weeks | None |
| **W1** | P30 OpenScholar federation source | ~1 week | v2.1 P21 router |
| **W1** | P31 Deep Research Bench nightly CI | ~1.5 weeks | v2.1 P21 router; P29 gates feed FACT |
| **W2** | P32 Tournament + Elo orchestration | ~2 weeks | P28 (heartbeat fires Tournament cycles); P29 (3-gate AND inside Debate) |

Total: **~7 weeks of person-time** for the v2.2 surface. W0 phases can
ship in parallel; W1 depends on W0 only for cross-test stability;
W2 depends on W0 + W1.

---

## §5 — Deferred to v2.3 / v2.4

| Lift | Plan |
|---|---|
| Tree-search experiment manager (Sakana) | v2.3 P33 |
| Co-STORM mind-map as Wiki backbone | v2.3 P34 |
| TTD-DR draft-as-state writer | v2.3 P35 |
| Compete on AstaBench + BrowseComp-Plus | v2.3 P36 |
| Tongyi IterResearch "Heavy" mode | v2.4 P37 |
| smolagents CodeAgent dispatch | v2.4 P38 |
| Search-R1 / GRPO RL recipe (Gap 1 closure) | v2.4 P39 |
| AgentPRM / HiPRAG process-reward rubrics | v2.4 P40 |
| Biomni datalake + Know-How Library template | v2.4 P41 |
| AgentRxiv multi-instance shared preprint | v2.5 (when Polaris fleets) |

---

## §6 — Success criteria for v2.2 as a whole

- ✅ Daemon runs under heartbeat schedule with all three cycle types
  firing on a planted 24-hour fixture.
- ✅ Three-gate AND rejects ≥ 95% of a planted attribution-mismatch +
  contradiction-mismatch + retracted-source corpus.
- ✅ OpenScholar passages enter the cache with correct tier resolution;
  a 100-passage sample shows < 1% tier-misassignment.
- ✅ Deep Research Bench nightly CI produces stable RACE + FACT scores
  on a frozen task fixture; FACT score correlates with planted-citation
  faithfulness.
- ✅ A 12-hypothesis tournament with BL-tuple thresholds runs end-to-end
  on a synthetic program without breaking existing tests.
- ✅ All 469 existing polaris tests still pass.

---

## §7 — One-paragraph summary

This plan closes the *agent-surface* tier of the May-2026 deep-research
gap in five phases: **P28** introduces a CORAL-style heartbeat scheduler
that turns Polaris's existing idle modes (Sleep / Housekeeping /
SelfEvolve) from queue-empty fallbacks into clock-scheduled cycles
(Reflection / Consolidation / Redirection); **P29** generalises ClaimGate
into a three-gate AND (ClaimGate × AttributionAlignmentGate ×
TriangulationGate) with retraction-awareness promoted from a tier label
to a hard precondition; **P30** adds OpenScholar's 45M-paper datastore
as a passage-level T1 federation source; **P31** wires LangChain's Deep
Research Bench (RACE + FACT) into `polaris-evals` as nightly CI;
**P32** generalises the cross-family adversarial *pair* into a Co-
Scientist-style *population* with Elo over candidate hypotheses, and
rewrites bright-line gates to accept (elo_min, evidence_count_min)
threshold tuples. Total effort: ~7 weeks. v1 / v2 / v2.1 invariants are
preserved verbatim; three new invariants are added (heartbeat
orthogonal to queue state; three-gate AND; retraction precondition).
v2.3 (next plan) covers the *architecture* tier (tree search, mind-map,
TTD-DR writer); v2.4 covers the *training* tier (RL recipe, CodeAgent,
process-reward rubrics) — the single biggest unrealised lever.

---

## §8 — What "proceed later" means

When you say "go", we'll:

1. **Open a tracking task per phase** (5 tasks).
2. **Start P28** in `packages/polaris-daemon/src/polaris_daemon/heartbeat.py`. ~1 week.
3. **Schedule P29 + P30 in parallel** with P28 once heartbeat fires.
4. **Wire P31 once P29's FACT axis is stable.**
5. **P32 closes v2.2 once P28 and P29 are done.**

Until then, this plan is the contract. Specific changes to scope,
sequencing, or success criteria should land here as edits before code
moves.
