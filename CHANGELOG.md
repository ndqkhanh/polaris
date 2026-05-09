# Polaris Changelog

All notable changes to Polaris are documented in this file.

The format is loosely based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses semantic-ish versioning.

## [0.13.0] — v2.5 memory-tier landing (unreleased)

Roadmap source: [`POLARIS_V2_5_MEMORY_PLAN.md`](POLARIS_V2_5_MEMORY_PLAN.md).
Ships the *memory-tier* — Personalized PageRank fusion retrieval over the
Program Graph (HippoRAG 2), bi-temporal validity on every claim
(Graphiti / Zep), and a Letta-style memory-tool surface that puts every
memory op into the HIR trace.

### Added — Phase 42: PPR-fusion retrieval

- **`polaris-core.memory.ppr_fusion`** — `PPRRetriever` combines
  Personalized PageRank over the Program Graph with dense embedding
  cosine. Source:
  [HippoRAG 2 (arXiv 2502.14802, ICML 2025)](https://arxiv.org/abs/2502.14802).
  - `PersonalizedPageRank` runs sparse-iteration PPR over arbitrary
    adjacency dicts (Program Graph today, WikiGraph tomorrow); seeds
    fall back to uniform on unknown ids.
  - Three caller-injectable Protocols (`Embedder`, `EntityExtractor`,
    `RetrievalResult`) — production wires BGE-M3 / Voyage / LLM-judge;
    `HashEmbedder` + `TitleEntityExtractor` are zero-dep stubs for
    tests + cold-start.
  - `alpha` knob mixes cosine vs PPR (1.0 = pure dense, 0.0 = pure
    PPR); decision recorded on every result.
- **17 tests** across hash-embedder, entity extractor, PPR walk, and
  retriever fusion behavior.

### Added — Phase 43: Temporal validity on claims

- **`polaris-core.memory.provenance.Claim`** extended with
  `valid_at` / `invalid_at` / `retraction_reason` fields. Source:
  [Graphiti / Zep](https://github.com/getzep/zep).
  - `Claim.is_active_at(query_ts)` — bi-temporal point-in-time check;
    legacy claims read with `valid_at = emitted_ts` for backwards-compat.
  - `Claim.is_retracted` — convenience boolean.
- **`ProvenanceLedger`** gained `retract()`, `un_retract()`,
  `active_at()`, `active_now()`. Append-only: retractions are appended
  rows, never overwrites; original emit row is preserved for audit.
- **PPR retrieval `active_at` filter** — `PPRRetriever.retrieve` now
  excludes claims invalid at the query timestamp.
- **Bright-line: `BL-CLAIM-RETRACT-AUDIT`** — `retract()` /
  `un_retract()` reject empty reason strings; audit chain unbroken.
- **18 tests** across is_active_at semantics, retract / un_retract /
  re-load, and active_at query-window correctness.

### Added — Phase 44: Memory tool-call surface

- **`polaris-core.memory.memory_tools`** — `MemoryToolset` exposes
  every memory op as a typed HIR tool call. Source:
  [Letta](https://github.com/letta-ai/letta).
  - `claim_emit` — runs the optional `gate` callback (composable with
    the v2.2 three-gate AND), persists, emits start/end events.
  - `claim_search` — wraps `PPRRetriever.retrieve` + emits start/end.
  - `claim_retract` — wraps `ProvenanceLedger.retract` + single
    retract event.
  - `improve` — heartbeat hook; rebuilds the retriever index over
    `active_now()` and reports `ImproveResult`.
  - `three_gate_and(...)` factory wires the v2.2 P29 chain
    (ClaimGate × AttributionAlignmentGate × TriangulationGate) into a
    `GateFn` that `MemoryToolset` accepts directly. Optional
    `passage_resolver` and `alternative_resolver` callbacks supply
    per-claim text inputs to the attribution gate.
- **`HIREventKind`** extended with seven memory ops:
  `MEMORY_CLAIM_EMIT_START` / `_END`, `MEMORY_CLAIM_SEARCH_START` /
  `_END`, `MEMORY_CLAIM_RETRACT`, `MEMORY_IMPROVE_START` / `_END`.
- **Bright-line: `BL-MEMORY-TOOL-COST`** — over-cap memory ops emit a
  `BUDGET_CAP_HIT` event (subsystem=`MemoryToolset`) but do *not*
  silently skip; the runtime can choose to queue.
- **18 tests** across emit/search/retract/improve, gate rejection,
  cost tracking, payload preview truncation, plus four for the
  three-gate AND wiring (no-evidence reject, aligned passage admit,
  misattributed reject via alternatives, passage-resolver round-trip).

### Test impact

- 241 tests passing in `polaris-core` (`+36` over v2.4) — all v2.5
  surface lands without regression.

---

## [0.12.0] — v2.4 deep-research-roadmap tier-2 landing (unreleased)

Roadmap source: [`POLARIS_V2_4_DEEP_RESEARCH_PLAN.md`](POLARIS_V2_4_DEEP_RESEARCH_PLAN.md).
Ships the *training-surface* tier — interfaces, reward schemas, and
process-reward rubrics that turn Polaris's bright-lines into RL training
signals.

### Added — Phase 37: IterResearch Heavy mode

- **`polaris-core.loop.heavy_mode`** — `HeavyModeDispatcher` rolls out
  N candidate trajectories with cost-envelope enforcement; default
  `select_max_score` selection function. Source:
  [Tongyi DeepResearch](https://github.com/Alibaba-NLP/DeepResearch).
- **Bright-line: `BL-HEAVY-MODE-COST`** — refuses to launch a rollout
  that would push spend past the program's envelope.

### Added — Phase 38: smolagents CodeAgent dispatch

- **`polaris-skills.codeagent`** — code-as-tool-call dispatch with
  sandbox abstraction. Source:
  [huggingface/smolagents](https://github.com/huggingface/smolagents).
  - `Sandbox` protocol + `LocalSandbox` (test-only) with restricted
    builtins (no `open` / `__import__` / `exec`).
  - `CodeAgentDispatcher` runs code and surfaces `BL-*` trips as
    structured `CodeRunResult` data.
- **Bright-lines:** `BL-CODEAGENT-NETWORK` (refuses outbound calls
  outside an explicit allowlist; subdomain matches are admitted),
  `BL-CODEAGENT-FS` (file-system writes cannot escape the sandbox
  root via `is_path_inside_root`).

### Added — Phase 39: Search-R1 / GRPO RL recipe scaffold

- **NEW package: `polaris-research`** — top-level package, no other
  module depends on it. Source:
  [Search-R1 (arXiv 2503.09516)](https://arxiv.org/abs/2503.09516) +
  Tongyi GRPO recipe.
  - `polaris_research.rl.PolarisReward` — rule-based outcome bonus +
    tier-shaping penalty (T3 grounding when T1/T2 reachable, RED
    grounding strong penalty).
  - `polaris_research.rl.RewardOutcome.assert_no_bypass()` —
    `BL-REWARD-BYPASS` guard: positive reward + bright-line trip is a
    bug, asserted on every call.
  - `polaris_research.rl.RetrievedTokenMask` — Search-R1 token-mask
    spec; `from_spans` builder validates bounds + non-overlap.
  - `polaris_research.rl.TrainerInterface` — protocol that any GRPO
    trainer (veRL / TRL / OpenRLHF) must satisfy.
- **Bright-lines:** `BL-TRAIN-LEAK` (training tasks cannot enter a
  research program graph), `BL-REWARD-BYPASS` (positive reward on a
  bright-line trip is a structural bug).

### Added — Phase 40: AgentPRM / HiPRAG process-reward rubrics

- **`polaris-skills.auto_creator.process_reward`** — process-reward
  rubrics usable as `BL-PROMOTE-SKILL` eval-gate criteria even
  without retraining. Sources:
  [AgentPRM (arXiv 2511.08325)](https://arxiv.org/abs/2511.08325),
  [HiPRAG (arXiv 2510.07794)](https://arxiv.org/abs/2510.07794).
  - `PromiseAndProgressRubric` — Jaccard alignment between each step's
    promise and progress; configurable `min_alignment_for_credit`.
  - `HierarchicalRetrievalRubric` — separate per-layer scores
    (query-decomposition / retrieval / synthesis); weighted aggregate.

### Added — Phase 41: Biomni datalake + Know-How Library template

- **`polaris-domains.biomed.datalake`** — `DatalakeRegistry` with
  `DatalakeKind` taxonomy (sequence / structure / expression /
  clinical / protocol / literature). Every register / refresh runs the
  existing `PHIGate`. Source:
  [snap-stanford/Biomni](https://github.com/snap-stanford/Biomni).
- **`polaris-domains.biomed.know_how`** — `KnowHowLibrary` of curated
  protocols with `trust_tier` metadata; per-tier filtering.
- **Bright-line: `BL-DATALAKE-PHI`** — datalake entries that fail the
  PHI gate at register or refresh raise `DatalakePHIError`.

### Invariants added (v2.4)

15. **Reward shaping respects bright lines.** Every `BL-*` gate maps
    to a positive (passes) or negative (trips) shaped reward; RL
    training cannot learn to bypass a gate.
16. **Training inputs are eval-isolated.** Mirror of `BL-EVAL-LEAK`
    for the training surface.

### Tests

- `+ 5` Heavy-mode dispatcher tests (P37).
- `+ 12` CodeAgent dispatch + sandbox tests (P38).
- `+ 11` RL recipe scaffold tests (P39).
- `+ 9` process-reward rubric tests (P40).
- `+ 9` Biomed datalake + Know-How tests (P41).
- **Total: 641 polaris tests pass; zero regressions vs. 0.11.0.**

---

## [0.11.0] — v2.3 deep-research-roadmap tier-1 landing (unreleased)

Roadmap source: [`POLARIS_V2_3_DEEP_RESEARCH_PLAN.md`](POLARIS_V2_3_DEEP_RESEARCH_PLAN.md).
Closes architecture Gaps 2 (single-threaded → tree-searched) and 3
(flat-markdown Wiki → typed mind-map).

### Added — Phase 33: tree-search experiment manager (Sakana)

- **`polaris-skills.research`** — new sub-package. Source:
  [AI Scientist v2 (arXiv 2504.08066)](https://arxiv.org/abs/2504.08066).
  - `BranchAndPruneController` — best-first MCTS-lite with the v2.2
    three-gate AND wired in as the commit check; bright-line trips
    surface as structured `BranchOutcome` data.
  - `TreeNode` / `BranchConfig` / `BranchOutcome` / `NodeStatus` /
    `CommitVerdict` — the controller's typed surface.
- **`polaris-domains.ml.experiment_manager`** — `ExperimentManager`
  binds the controller to the ML domain shell; commit evaluator wraps
  `polaris_core.permissions.gates.gate_chain`.
- **Bright-lines:** `BL-TREE-COMMIT` (commits must pass three-gate
  AND), `BL-TREE-COST` (expansion respects program cost envelope).

### Added — Phase 34: Co-STORM mind-map Wiki backbone

- **`polaris-core.memory.wiki_graph`** — typed mind-map graph
  alongside the existing `wiki/store.py`. Source:
  [stanford-oval/storm](https://github.com/stanford-oval/storm)
  (Co-STORM module).
  - `WikiNode` / `WikiNodeKind` (claim / source / contradiction /
    question / finding / outline) and `WikiEdge` / `WikiEdgeKind`
    (supports / cites / contradicts / clarifies / derived_from /
    under).
  - Append-only JSONL persistence; reload-safe; `render_to_markdown`
    for callers that only need the flat view.
- **Bright-line: `BL-WIKI-GRAPH-LEAK`** — eval-purpose nodes cannot
  edge to research-purpose nodes (mirrors `BL-EVAL-LEAK` discipline
  inside the typed graph).

### Added — Phase 35: TTD-DR draft-diffusion writer

- **`polaris-skills.writing.draft_diffusion`** — diffusion-style
  writer where the draft is the canonical state. Source:
  [TTD-DR (arXiv 2507.16075)](https://arxiv.org/abs/2507.16075).
  - `DraftDiffusion.run` runs an uncertainty → patch loop; per-patch
    `gate(span, new_text)` adapts the v2.2 three-gate AND.
  - Default uncertainty detector flags hedge markers (`unclear`,
    `possibly`, `further work`, `[?]`, `TBD`); LLM-backed override
    via `detect_uncertain_spans`.
  - `DiffusionResult` records every accepted / rejected patch with
    bright-line code; rejected patches do not mutate the canonical
    draft.
- **Bright-line: `BL-DRAFT-PATCH-GATE`** — every patch passes the
  three-gate AND before it is applied.

### Added — Phase 36: AstaBench + BrowseComp-Plus harnesses

- **`polaris-evals.benchmarks.asta_bench`** — Ai2 multi-axis bench
  harness. 11-sub-bench `AstaSubBench` taxonomy + `CostMeter`
  (wall-time + USD + tasks-per-dollar). Source:
  [AstaBench (Ai2)](https://allenai.org/asta/bench).
- **`polaris-evals.benchmarks.browsecomp_plus`** — Waterloo fixed-
  corpus + graded citations harness. `CitationGrader` scores
  precision / recall / F1 against the task's gold supporting-doc
  set, plus answer-match. Source:
  [BrowseComp-Plus (arXiv 2508.06600, ACL 2026)](https://arxiv.org/abs/2508.06600).
- Both harnesses surface `BL-EVAL-LEAK` via the shared
  `assert_eval_isolation` guard from P31.

### Invariants added (v2.3)

13. **Branch commits pass the three-gate AND.** Tree-search nodes
    pass ClaimGate × AttributionAlignmentGate × TriangulationGate
    before commit.
14. **Wiki edits are typed graph operations.** The Wiki is a typed
    `WikiGraph`; flat markdown is a render, not the canonical state.

### Tests

- `+ 8` tree-search controller tests + `+ 2` ExperimentManager tests (P33).
- `+ 7` WikiGraph tests (P34).
- `+ 6` draft-diffusion writer tests (P35).
- `+ 5` AstaBench + `+ 7` BrowseComp-Plus tests (P36).
- **Total: 595 polaris tests pass; zero regressions vs. 0.10.0.**

---

## [0.10.0] — v2.2 deep-research-roadmap tier-0 landing (unreleased)

Roadmap source: [`POLARIS_V2_2_DEEP_RESEARCH_PLAN.md`](POLARIS_V2_2_DEEP_RESEARCH_PLAN.md)
+ synthesis chapter [`docs/172-polaris-2026-deep-research-roadmap`](../../docs/172-polaris-2026-deep-research-roadmap.md).
Closes Gaps 4 (opportunistic idle modes → heartbeat-scheduled cycles)
and 5 (one-axis evidence gate → three-gate AND).

### Added — Phase 28: heartbeat scheduler (CORAL-style)

- **`polaris-daemon`** extended to honour clock-driven cycles
  orthogonal to queue state. Source: [CORAL (arXiv 2604.01658)](https://arxiv.org/abs/2604.01658).
  - `polaris_daemon.cycles.CycleKind` — closed enum
    `{REFLECT, CONSOLIDATE, REDIRECT}` with priority order
    `REDIRECT > REFLECT > CONSOLIDATE`.
  - `polaris_daemon.cycles.CycleResult` / `CycleCallback` /
    `noop_callback(kind)` — typed cycle outcomes for HIR rendering.
  - `polaris_daemon.heartbeat.Heartbeat` — cadence-tracker with
    `due_cycles(now)`, `seed`, `mark_fired`, `time_until_next`.
    Defaults: reflect 10 min, consolidate 1 h, redirect 4 h.
  - `polaris_daemon.heartbeat.fire_cycle` — exception-safe dispatch
    that turns callback exceptions into `CycleResult(ok=False)`.
  - `Daemon` accepts `heartbeat=` and `clock=`; `tick()` consults the
    heartbeat *before* `pop_next` so a queue-full daemon still honours
    cadenced cycles. `DaemonResult` gains `heartbeat_cycles` /
    `heartbeat_failures` counters.
- **`polaris-skills`** ships the cycle callbacks:
  - `polaris_skills.heartbeat.make_reflect_callback(bank)` — writes
    one liveness entry to the ReasoningBank tagged `heartbeat-reflect`.
  - `polaris_skills.heartbeat.make_consolidate_callback(events_path)`
    — runs `auto_creator.PatternDetector` + `propose_candidate`;
    promotion remains gated by `BL-PROMOTE-SKILL`.
  - `polaris_skills.heartbeat.make_redirect_callback(bank)` — surfaces
    a pivot intent when negatively-scored heuristics dominate the
    bank; trips `BL-HEARTBEAT-REDIRECT` past `hitl_threshold`.
- **`polaris-core/observability`** adds six HIR event kinds:
  `Heartbeat.{reflect,consolidate,redirect}.{start,end}`.

### Added — Phase 29: two-axis evidence gates

- **`polaris-core.permissions.gates`** — new package implementing the
  three-gate AND composition called for in v2.2 invariant 11. Sources:
  [CiteGuard (arXiv 2510.17853)](https://arxiv.org/abs/2510.17853),
  [Contradiction-to-Consensus (arXiv 2602.18693)](https://arxiv.org/abs/2602.18693),
  [JMIR 2026 e88766](https://www.jmir.org/2026/1/e88766) (retraction-citation audit).
  - `AttributionAlignmentGate` — Jaccard-over-content-tokens (default;
    LLM-backed override via `_score`) with plural-collapse
    tokenisation. Trips `BL-CITE-ATTRIBUTION` when no cited row clears
    `min_alignment` *or* an alternative passage outscores every cited
    row (the misattribution case).
  - `TriangulationGate` — group-by-`source_kind`, tier-weighted vote
    (T1=3, T2=2, T3=1, RED=0). Trips `BL-CITE-TRIANGULATION` on any
    non-RED disagreement signal across two or more source kinds; emits
    `speculative=True` when only one source kind covers the claim.
    `DISAGREE:` note prefix and `kind="counter-evidence"` are the
    canonical disagreement markers.
  - `gate_chain(...)` — runs ClaimGate-precondition → Attribution →
    Triangulation with explicit short-circuit; `GateChainVerdict`
    records which gate tripped and why.
- **`polaris-mcp.retraction`** — `RetractionPrecondition` wraps the
  existing `polaris_trust.RetractionWatchDB` and refuses cache writes
  for retracted DOIs unless `include_retracted=True` (HITL bypass).
  Trips `BL-RETRACTED-FETCH`. `check_or_raise` raises
  `RetractedFetchRefused`; `filter(dois)` partitions a batch into
  admitted / refused.

### Invariants added

10. **Heartbeat is orthogonal to queue state** — cycle dispatch happens
    *before* `pop_next`. A queue-full daemon still honours heartbeats.
11. **Three-gate AND** — every claim passes ClaimGate AND
    AttributionAlignmentGate AND TriangulationGate; any one failure
    rejects the claim and writes a typed failure row.
12. **Retraction is a precondition** — a retracted DOI cannot enter
    `~/.polaris/cache/` without an explicit `include_retracted=True`
    HITL-gated override.

### Bright-line gates added

- `BL-CITE-ATTRIBUTION` — claim citation fails alignment threshold or
  an alternative outscores it.
- `BL-CITE-TRIANGULATION` — inter-source disagreement detected, or
  only one source kind covers the claim (speculative).
- `BL-CLAIM-NO-EVIDENCE` — gate-chain precondition; surfaced when the
  chain runs without any Evidence rows.
- `BL-RETRACTED-FETCH` — fetch attempt of a retracted DOI; both the
  veto and the HITL-bypass paths emit the code so the audit row records
  it.
- `BL-HEARTBEAT-REDIRECT` — Redirect cycle's pivot signal exceeds
  `hitl_threshold`.

### Added — Phase 30: OpenScholar T1 federation source

- **`polaris-mcp.servers.openscholar.OpenScholarServer`** — exposes the
  AI2 / UW 45M-paper datastore as a Polaris federation source. Three
  endpoints: `/search` (passage retrieval), `/paper/{id}` (Work
  metadata), `/paper/{id}/passages` (chunked passages). Source:
  [OpenScholar (arXiv 2411.14199)](https://arxiv.org/abs/2411.14199),
  *Nature* Feb 2026.
  - `Passage` dataclass — passage-level Evidence row with
    `passage_offset`, `licence`, `trust_tier`.
  - `resolve_passage_tier(venue, source_url)` — PubMed / NeurIPS-class
    venues → `T1-PEER-REVIEWED`; bioRxiv / arXiv → `T2-PREPRINT`;
    default `T2-PREPRINT`.
  - `is_open_licence(licence)` — admits CC-BY family + public-domain;
    refuses closed-access at `BL-OPENSCHOLAR-LICENCE`.
- `polaris-mcp.schema.SOURCE_KINDS` extended with `"openscholar"`.

### Added — Phase 31: Deep Research Bench nightly CI harness

- **`polaris-evals.benchmarks.deep_research_bench`** — public-leaderboard
  harness for Tsinghua's RACE + FACT 100-task bench. Source:
  [DeepResearch Bench (arXiv 2506.11763)](https://arxiv.org/abs/2506.11763).
  - `Task` / `TaskFieldCategory` / `load_tasks(path)` — JSONL-backed
    task spec loader with a five-category fixture
    (`DEFAULT_FIXTURE_TASKS`) for hermetic CI smoke runs.
  - `RACEJudge` — dynamic-weight rubric (insightfulness / depth /
    structure / breadth) with per-category weights mirroring the DRB
    taxonomy. LLM-backed override via `_score_*`.
  - `FactScorer` — composes `polaris_evals.score_faithfulness` with
    tier-weighted citation quality (T1=1.0, T2=0.7, T3=0.4, RED=0.0).
  - `run_deep_research_bench(tasks, workflow)` + `DeepResearchHarness`
    — runner + persistence to `<root>/<run_id>/{<task>.json,
    run_summary.json}`.
  - `assert_eval_isolation(output)` — hard guard refusing to ingest
    eval-purpose `WorkflowOutput` back into the program graph.

### Added — Phase 32: Tournament + Elo orchestration (Co-Scientist)

- **`polaris-core.orchestration`** — generalises the cross-family
  adversarial *pair* into a *population* with Elo ranking. Source:
  [Towards an AI Co-Scientist (arXiv 2502.18864)](https://arxiv.org/abs/2502.18864).
  - `Hypothesis` / `HypothesisPool` — frozen dataclass with
    `generation` + `ancestor_id` lineage; pool dedupes by id.
  - `EloLedger` / `EloEntry` — append-only JSONL persisting every
    debate outcome; replay reconstructs ratings deterministically.
    `expected_score`, `update_elo` (K=24 default).
  - `Debate(judge_family, family_lookup)` — pairwise judge enforcing
    ADR-002's cross-family invariant; refuses any pairing where the
    judge's family matches a candidate's
    (`CrossFamilyInvariantError`). Default `_decide` is
    more-evidence-wins → tie-broken-by-shorter-claim → draw.
  - `schedule_neighbours(...)` — Jaccard-overlap proximity pairing,
    deduplicated and sorted by descending overlap.
  - `propose_mutations(parent, neighbour=None)` — emits one child per
    `MutationKind` (generalise / specialise / cross_pollinate);
    children carry `ancestor_id` and `generation + 1`.
  - `GateThreshold(elo_min, evidence_count_min)` + `MetaReview` —
    threshold-tuple bright-line gate compatible with v1 single-pass
    behaviour; defaults `(None, None)` match every hypothesis.
  - `Tournament.at(pool, ledger_path, debate)` — round-driven loop
    that pairs neighbours, runs debates, and persists Elo updates.

### Bright-line gates added (P30 / P31 / P32)

- `BL-OPENSCHOLAR-LICENCE` — only fetch passages whose source paper
  carries an open-access licence per OpenScholar metadata; closed-
  access rows dropped before they enter Polaris.
- `BL-EVAL-LEAK` — eval task corpora cannot enter the program graph
  as research evidence; runner refuses any
  `WorkflowOutput.purpose != "eval"`.
- `BL-TOURNAMENT-PROMOTE` — graduation past a program's
  `GateThreshold` requires HITL.
- `BL-TOURNAMENT-COST` — threshold envelope honours per-program cost
  caps; surfaced via `evaluate_threshold` reason strings.

### Tests

- `+ 12` daemon heartbeat tests (P28).
- `+ 9` skills heartbeat-callback tests (P28).
- `+ 22` evidence-gate tests (P29).
- `+ 16` OpenScholar source tests (P30).
- `+ 14` Deep Research Bench harness tests (P31).
- `+ 20` Tournament + Elo orchestration tests (P32).
- **Total: 562 polaris tests pass; zero regressions vs. 0.9.0.**

### Deferred

- v2.3: tree-search experiment manager (Sakana), Co-STORM mind-map
  Wiki backbone, TTD-DR draft-as-state writer, AstaBench / BrowseComp-Plus
  competition harnesses.
- v2.4: Tongyi IterResearch "Heavy" mode, smolagents CodeAgent
  dispatch, Search-R1 / GRPO RL recipe (the single biggest unrealised
  lever, per `docs/172` §3 Gap 1).

---

## [0.9.0] — v2.1 source federation full landing (unreleased)

### Added — Phase 22: citation graph substrate

- **`polaris-graph` v0.2.0** is no longer a scaffold. Ships:
  - `polaris_graph.backbone.OpenAlexBackbone` — Work-by-id +
    references + cited-by, with a `mailto` polite-pool option.
  - `polaris_graph.backbone.S2Overlay` — Semantic Scholar TLDR + citation
    count overlay.
  - `polaris_graph.walk.citation_walk` + `WalkBudget` — breadth-first
    forward / backward walks with hard caps; trips
    `BL-GRAPH-WALK-LARGE` if `max_works > 5000`.
  - `polaris_graph.fingerprint.AuthorFingerprint` /
    `build_author_fingerprint` — topic terms, venue histogram, output
    volume, year window. Feeds the existing `idea-triage` (P4) novelty
    score.
- New `lit-graph-walk` skill (`SKILL.md` + tools).

### Added — Phase 23: continual ingestion

- **`polaris-watch` v0.2.0** is no longer a scaffold. Ships:
  - `polaris_watch.WatchRegistry` — JSONL-backed per-program watch list
    (append-only, edit-by-disable convention).
  - `polaris_watch.targets.ArxivTopicTarget` — arXiv topic + keyword
    filter watcher.
  - `polaris_watch.targets.RSSFeedTarget` — generic RSS / Atom watcher.
  - `polaris_watch.NoveltyScorer` — fast-slot dedupe + relevance filter.
  - `polaris_watch.Poller` — cost-bounded one-cycle poll engine.
  - `polaris_watch.enqueue_triage_tasks` — adapter that drops survivors
    into the daemon backlog as `idea-triage` tasks.

### Added — Phase 24: trust tiering and retraction watch

- **`polaris-trust` v0.2.0** is no longer a scaffold. Ships:
  - `polaris_trust.RetractionWatchDB` — JSONL retracted-DOI index with
    a Retraction Watch CSV ingester.
  - `polaris_trust.AuthoritySignals` — file-backed venue-tier +
    author-h-index lookups.
  - `polaris_trust.ReplicationTracker` — `(original_doi, replicating_doi,
    outcome)` link store.
  - `polaris_trust.apply_trust_label` — structural tier classifier
    populates `Evidence.trust_tier` from source kind + retraction +
    replication signals.
  - `polaris_trust.TrustGateHook` — block 08 / ClaimGate hook that
    refuses claims grounded only in `RED-*` evidence
    (`BL-EVIDENCE-RETRACTED`) and surfaces `T3`-only claims as
    speculative (`BL-EVIDENCE-T3-ONLY`).
- New `replication-check` skill (`SKILL.md` + tools).

### Added — Phase 25: cross-source triangulation verifier

- **`polaris-evals`** extended:
  - `polaris_evals.triangulate(claim, evidence, evidence_bodies?)` →
    `TriangulationVerdict { verdict, rationale, sources, diversity,
    numeric_agreements, numeric_conflicts, extracted_numbers }`.
  - `polaris_evals.source_diversity` — share-of-distinct-`source_kind`s
    metric.
  - Structural-first: numeric-agreement counting runs before any LLM
    judge; `BL-VERIFIER-DISAGREEMENT` polarity-flipping disagreements
    surface explicitly.

### Added — Phase 26: domain-aware retrieval routing

- `DomainShell.source_priority` typed contract on the base class.
  Every built-in shell now declares its preferred `source_kind`
  ordering:
  - **ML** — openalex → arxiv → semantic_scholar → crossref → github → huggingface.
  - **Biomed** — pubmed → biorxiv → openalex → crossref → arxiv.
  - **Math** — arxiv → openalex → crossref.
  - **Physics** — arxiv → openalex → crossref.
  - **Social** — openalex → crossref → arxiv.
  - **Engineering** — github → openalex → crossref → huggingface → arxiv.
- `SourceRouter.search(..., kinds=shell.source_priority)` honours the
  ordering. Cross-domain programs union priorities in declared order.

### Added — Phase 27: author and lab memory

- `polaris_graph.authors.AuthorRecord` / `AuthorStore` — ORCID-shaped
  records with consent-to-track flag (per-author opt-in only).
- `polaris_graph.authors.AuthorDeduper` / `dedupe_author_names` —
  collapses `A. Adams` / `Alice Adams` / `Adams, Alice` to a single
  canonical key.
- `polaris_graph.institutions.Institution` / `InstitutionStore` —
  ROR-shaped registry with alias lookup.
- `polaris_graph.funders.FundingRegistry` — Crossref Funder Registry
  shape + `conflicts(author_funders_by_doi, cited_dois)` helper that
  surfaces shared-funder COI signals.
- New `author-fingerprint` and `conflict-check` skills.

### Tests

- 64 new tests across `polaris-graph`, `polaris-watch`, `polaris-trust`,
  `polaris-evals`, `polaris-domains`, and `polaris-mcp`.
- Total suite: **469 tests, 100% passing**, no live network required.

### Added — Phase 21: source federation

- **`polaris-mcp` v0.2.0** — block 17 is no longer a stub. The
  package now ships the source federation backbone:
  - `polaris_mcp.router.SourceRouter` — fan-out, dedupe, breaker-aware.
  - `polaris_mcp.registry.SourceRegistry` — typed source registry.
  - `polaris_mcp.cache.HashAddressedCache` — content-hashed disk cache
    with sidecar metadata + tamper-evidence on hash mismatch.
  - `polaris_mcp.circuit_breaker.CircuitBreaker` — three-state
    (closed / open / half-open) per-source breaker.
  - `polaris_mcp.schema.Work` — canonical Work record with `derive_canonical_id`
    priority chain (DOI > arXiv > S2 > OpenAlex > fallback).
  - `polaris_mcp.SOURCE_KINDS` — closed source-kind taxonomy.
- **Three source servers shipped**, all free, no API key required:
  - `polaris_mcp.servers.ArxivServer` — arXiv API (Atom XML).
  - `polaris_mcp.servers.OpenAlexServer` — OpenAlex 250M-work graph
    (with optional polite-pool `mailto`).
  - `polaris_mcp.servers.CrossrefServer` — Crossref REST DOI metadata.
- **`polaris_mcp.servers.HttpTransport`** protocol — every server
  takes an injectable transport (`UrllibTransport` is default,
  stdlib only); tests use `FakeTransport` for hermetic CI.
- **`Evidence` schema extended** with v2.1 federated-source fields
  (backwards-compatible defaults):
  - `source_kind`, `source_id`, `source_version` — populated by the
    source server emitting the row.
  - `trust_tier` — defaults to `"legacy"` until P24 labels it.
  - Pre-P21 rows read back with `trust_tier="legacy"`.
- **`lit-search-multi` skill** — multi-source literature search via
  the federation router. Ships alongside the existing `research-lit`
  (in-memory corpus) skill; both remain valid.

### Added — Phase 22 / 23 / 24 scaffolds

- **`polaris-graph` (v0.1.0)** — Phase 22 scaffold. Empty package;
  `polaris_graph.__version__` is the only stable surface. Implementation
  lands in P22 (citation graph substrate).
- **`polaris-watch` (v0.1.0)** — Phase 23 scaffold. Empty package;
  implementation lands in P23 (continual ingestion).
- **`polaris-trust` (v0.1.0)** — Phase 24 partial scaffold. Ships the
  stable `TrustTier` enum (T1/T2/T3/RED/legacy) so P21 evidence rows
  can pre-populate `trust_tier` without depending on the full P24
  implementation.
- All three packages added to workspace `pyproject.toml`
  (`tool.ruff.src`, `tool.pytest.ini_options.testpaths`).

### Added — Bright-line gates (registered, deferred enforcement)

- `BL-WEBFETCH-DOMAIN` — reaching outside an allowlisted domain set
  requires per-program HITL.
- `BL-API-KEY-USE` — first use of a paid API per program prompts.
- `BL-PII-FETCH` — sources that may surface PII escalate.
- `BL-GRAPH-WALK-LARGE` — large citation-graph walks require HITL.
- `BL-WATCH-AUTO-INGEST` — high-volume watch targets require HITL.
- `BL-EVIDENCE-DECAYED` — claims with decayed evidence pause.
- `BL-EVIDENCE-RETRACTED` — ClaimGate refuses retracted-only claims.
- `BL-EVIDENCE-T3-ONLY` — T3-only claims escalate in non-yolo postures.
- `BL-VERIFIER-DISAGREEMENT` — polarity-flipping disagreement escalates.
- `BL-AUTHOR-PORTRAIT-PUBLISH` — publishing author portraits requires HITL.

### Added — Documentation

- `POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md` — full v2.1 supplement.
- `docs/research/p21-source-federation.md` through
  `docs/research/p27-author-lab-memory.md` — seven per-phase pages.
- `docs/architecture.md`, `docs/architecture-tradeoff.md`, and
  `docs/system-design.md` mounted under a new "Architecture" nav
  section in `mkdocs.yml`.
- `docs/research/roadmap.md` extended with the v2.1 line and a new
  "Critical path for v2.1" section (P21 → P22 → P25).

### Tests

- 45 new tests across `polaris-mcp`, `polaris-trust`, `polaris-graph`,
  `polaris-watch`, `polaris-core`, and `polaris-skills`. Total suite:
  **405 tests, 100% passing**, no live network required (every
  source server takes an injectable transport).

## [0.8.0] — Polaris rename + v2 plan suite (unreleased)

### Changed — Project rename: Ara → Polaris

- The project formerly known as **Ara** is now **Polaris**. The
  rename reflects the v2 expansion's ambition: Polaris (the North
  Star) as the navigation guide for multi-month research programmes
  across multiple domains. Rationale and alternatives considered
  documented in
  [`POLARIS_V2_PLAN.md`](POLARIS_V2_PLAN.md) §0.
- All eight packages renamed: `ara-core` → `polaris-core`,
  `ara-cli` → `polaris-cli`, `ara-daemon` → `polaris-daemon`,
  `ara-domains` → `polaris-domains`, `ara-skills` → `polaris-skills`,
  `ara-evals` → `polaris-evals`, `ara-mcp` → `polaris-mcp`,
  `ara-ops` → `polaris-ops`.
- All eight Python module roots renamed:
  `ara_core` → `polaris_core`, etc.
- Workspace marker `ara-workspace` → `polaris-workspace`.
- All proper-noun references in source files renamed:
  `Ara` → `Polaris` (case-preserving).
- `~/.ara/` workspace paths → `~/.polaris/`.
- `SOUL.md` identity statement: "I am Ara" → "I am Polaris".
- README.md, mkdocs.yml, all docs/ pages updated.
- Bright-line registry preserved verbatim (BL-DAEMON-START,
  BL-CAMERA-READY-SHIP, BL-RETRACTION, BL-DATASET-PII,
  BL-CHECKPOINT-PUBLISH, BL-PROMOTE-SKILL, BL-SPEND-OVER, etc. —
  identical names, owned by polaris-* packages).
- References to sibling project Lyra preserved unchanged.
- References to inspiration project ARIS preserved unchanged.
- Project root directory renamed: `projects/ara/` → `projects/polaris/`.

### Added — `POLARIS_V2_PLAN.md`

- Top-level v2 plan document (~79 KB, 1,150 lines) at
  [`POLARIS_V2_PLAN.md`](POLARIS_V2_PLAN.md). Covers:
    - §0 — Naming rationale (Ara → Polaris) with alternatives.
    - §1 — Vision for v2 (position in May-2026 landscape; identity
      invariants preserved).
    - §2 — Architecture overview with package map for v2.
    - §3 — Phase-by-phase plan (P8–P20).
    - §4 — Cross-cutting upgrades (logbook discipline, slug-keyed
      everything, skills-as-RLVR-training-data lifecycle, two-
      substrate observability, identity resilience under rename).
    - §5 — Migration sequencing with phase dependency diagram.
    - §6 — Risk register (10 risks + mitigations).
    - §7 — v2.0 release criteria (5 must-land phases for v2.0;
      v2.1+ patches in priority order).
    - §8 — Reading list (18 source artefacts in study order).
    - §9 — One-paragraph summary.

### Added — Phase plans P8–P20 in `docs/research/`

Thirteen new per-phase plan documents matching the format of the
existing P2–P7 pages:

- [`p8-memtier-memory-upgrade.md`](docs/research/p8-memtier-memory-upgrade.md) —
  tiered episodic + semantic + procedural memory; 5-signal retrieval;
  cognitive-weight attribution loop. Source: docs/151–153 (MEMTIER trilogy).
- [`p9-ctx2skill-self-play.md`](docs/research/p9-ctx2skill-self-play.md) —
  multi-agent self-play (Challenger / Reasoner / Judge) with
  Cross-Time Replay. Source: docs/154 (Ctx2Skill).
- [`p10-heavyskill-rlvr.md`](docs/research/p10-heavyskill-rlvr.md) —
  parallel reasoning + deliberation as portable inner skill, with
  RLVR pipeline. Source: docs/156 (HeavySkill).
- [`p11-feynman-verifier.md`](docs/research/p11-feynman-verifier.md) —
  Feynman-style Verifier subagent with authority to remove unsourced
  claims. Source: docs/155 (Feynman).
- [`p12-paper2agent-ingest.md`](docs/research/p12-paper2agent-ingest.md) —
  new `polaris-ingest` package; auto-converts research-paper repos
  into MCP-compatible Paper Agents. Source: docs/162 (Paper2Agent).
- [`p13-cost-discipline.md`](docs/research/p13-cost-discipline.md) —
  zero-cost monitoring; bounded-constant memory mode; minimal-
  toolset audit; per-cycle cost ledger; HUMAN_DIRECTIVE.md.
  Source: docs/160 (Deep Researcher Agent).
- [`p14-surfaces-and-gateway.md`](docs/research/p14-surfaces-and-gateway.md) —
  new `polaris-gateway` and `polaris-surfaces` packages; LangGraph-
  compatible API; six IM channels; Claude Code OAuth + Codex ACP;
  LangSmith + Langfuse tracing; setup wizard + doctor.
  Source: docs/163 (DeerFlow 2.0).
- [`p15-crewai-flows.md`](docs/research/p15-crewai-flows.md) —
  CrewAI-style Flows for compliance-heavy paths (camera-ready, IRB,
  daemon-start, large-run). Source: docs/164 (CrewAI).
- [`p16-ralph-fresh-context.md`](docs/research/p16-ralph-fresh-context.md) —
  Ralph fresh-context loop for code-producing skills; structured
  PRD + git-as-memory; bright-line discipline preserved.
  Source: docs/165 (Ralph).
- [`p17-memento-case-bank.md`](docs/research/p17-memento-case-bank.md) —
  Memento M-MDP case bank; soft-Q retrieval; reward-thresholded
  writes; dual-encoder retriever. Source: docs/106–109 (Memento).
- [`p18-tree-search-thinking.md`](docs/research/p18-tree-search-thinking.md) —
  Tree-of-Thoughts / LATS for hardest reasoning; process-reward
  modelling. Source: docs/15, docs/97.
- [`p19-knowledge-graph-substrate.md`](docs/research/p19-knowledge-graph-substrate.md) —
  cross-program typed entity graph; hybrid retrieval (BM25 + dense +
  KG traversal); SQLite-first. Source: docs/128–130.
- [`p20-temporal-durable-execution.md`](docs/research/p20-temporal-durable-execution.md) —
  optional Temporal substrate for multi-month programmes; signals +
  queries + crash-safe resume. Source: docs/150 (Temporal).

### Updated — `docs/research/roadmap.md`

- Snapshot table extended from P0–P7 to P0–P20.
- Status column updated: P2–P7 marked `done` (the Ara v0.7.0 line);
  P8–P20 marked `designed`.
- Added invariant 6: "Files are the durable substrate".
- Phase pages section split into "v1 line — completed in Ara v0.7.0"
  and "v2 line — designed for Polaris v0.8.0+".
- "How phases compose" section expanded with notes on additive
  composition for each v2 phase.
- New "Critical path for v2.0" section listing the five must-land
  phases (P8 + P11 + P12 + P13 + P14) for the v2.0 release.

### Notes on what *did not* change in v0.8.0

- The five existing identity invariants (cross-model adversarial pair,
  provenance for every claim, bright-line gates always escalate,
  skills are markdown-first, reproducibility ledger). These are
  load-bearing across all phases and remain unchanged. A sixth
  invariant ("files are the durable substrate") is added but does not
  conflict with any of the five.
- The 20+ existing bright-line gates. v2 phases add new gates but
  preserve every existing one.
- The eight-package monorepo structure. v2 adds three new packages
  (`polaris-ingest`, `polaris-gateway`, `polaris-surfaces`) without
  modifying the existing eight beyond rename.
- The four-mode CLI taxonomy (`edit_automatically`,
  `ask_before_edits`, `plan_mode`, `auto_mode`). v2 surfaces (web UI,
  IM channels, mobile companion) implement this same taxonomy on
  additional surfaces.

## [0.7.0] — Phases 2-7 implementation (unreleased)

### Added — Phase 2: ML domain shell + experiment lifecycle

- `polaris_domains.base`: `DomainShell` ABC, `EvidenceSpec`,
  `CitationStyle`, `EthicsGate`, `EthicsVerdict`, and `ShellRegistry`.
- `polaris_domains.ml`: `MLShell` with five evidence kinds (dataset,
  model_run, metric, ablation, paper), four citation styles
  (arXiv, DOI, OpenReview, Hugging Face), and four gates
  (`DatasetLicenseGate`, `DatasetPIIGate`,
  `CompetitiveFairComparisonGate`, `DatasetLeakageGate`).
- `polaris_ops.LabNotebook`: append-only JSONL run notebook with
  deterministic recipe hashing, run open/close lifecycle, and
  metric / artefact-hash recording.
- `polaris_ops.BudgetTracker` + `BudgetCap`: roll-up over the cost
  ledger with tier and family breakdown.
- `polaris_skills.builtin.experiment_lifecycle`: full design → open_run
  → record_metrics → analyse_runs → emit_experiment_claim toolkit
  with E2E workflow at `polaris_skills.workflows.experiment.run`.
- New ActionKinds + bright lines: `BL-DATASET-PII`,
  `BL-CHECKPOINT-PUBLISH`.

### Added — Phase 3: drafting, review, and submission

- `polaris_skills.writing`: `Document`, `DocumentSection`, `Citation`
  primitives + markdown renderer with anonymise mode.
- `polaris_skills.writing.gates`: `AnonymityGate`, `EmbargoGate`,
  `EmbargoMaterial`, and the `detect_anonymity_violations` scanner
  (GitHub URLs, emails, ORCIDs, forbidden author/institution names).
- `polaris_skills.writing.review`: pure functions
  `review_anonymity`, `review_claim_coverage`, `review_related_work`
  returning structured reports.
- `polaris_skills.builtin.draft_preprint` + `draft_blog_post` +
  `draft_talk_outline`: shared toolkit (`set_frontmatter`,
  `add_section`, `cite_paper`, `render_draft`,
  `review_anonymity_check`, `review_claim_coverage_check`,
  `review_related_work_check`, `submit_preprint`, `submit_venue`).
- `polaris_skills.builtin.review_anonymity` / `review_claim_coverage` /
  `review_related_work` skill definitions that re-export the shared
  tools.
- `polaris_skills.builtin.submit_arxiv` / `submit_openreview` /
  `submit_conference` bright-lined submission skills.
- `polaris_skills.workflows.draft.run`: end-to-end preprint workflow
  driven by a scripted executor + cross-family reviewer.

### Added — Phase 4: pre-research

- `polaris_skills.builtin.idea_triage`: adversarial triage skill
  (`register_idea`, `score_novelty`, `score_feasibility`,
  `score_impact`, `decide_triage`) with provenance-backed verdict
  emission and prior-art Paper-node attachment.
- `polaris_skills.builtin.program_init`: `init_program`, `add_question`,
  `add_task`, `set_budget_cap`; persists per-program config to
  `polaris-config.json`.
- `polaris_skills.builtin.draft_grant`: re-uses the drafting toolkit and
  adds the bright-lined `submit_grant` and `submit_irb` tools.
- `polaris_skills.workflows.pre_research`: `run_triage` + `run_init`
  orchestrators.
- New ActionKinds + bright lines: `BL-GRANT-SUBMIT`, `BL-IRB-SUBMIT`.

### Added — Phase 5: post-acceptance

- `polaris_skills.builtin.respond_to_reviews`: comment log (per-reviewer,
  per-severity), per-comment response with mandatory
  `evidence_locator`, and `render_response_letter` that refuses to
  render with unresolved comments.
- `polaris_skills.builtin.camera_ready`: bright-lined `ship_camera_ready`
  that persists DOI + venue + sign-off authors to `polaris-config.json`
  and links the camera-ready Artifact node back to the draft node.
- `polaris_skills.builtin.camera_ready.FileRetractionTool`: bright-lined
  retraction filing.
- `polaris_skills.builtin.track_impact`: append-only `impact.jsonl`
  tracker (citations, mentions, follow-ups).
- `polaris_skills.builtin.archive_program`: snapshot the program
  directory to a fresh target with per-file SHA-256 manifest.
- `polaris_skills.workflows.post_acceptance.run`: three-stage
  orchestration (review → camera-ready → archive) with explicit
  HITL approval flags so unit tests can drive the bright-lined steps
  end-to-end.
- New ActionKinds + bright lines: `BL-CAMERA-READY-SHIP`,
  `BL-RETRACTION`.
- `PermissionBridge.pre_approved_kinds`: HITL-confirmation registry
  that promotes specific bright-line + always-deny actions to ALLOW
  while still emitting the escalation event for audit.

### Added — Phase 6: other domain shells

- `polaris_domains.biomed`: PMID / DOI / NCT citations,
  `PHIGate` and `IRBApprovalGate`.
- `polaris_domains.math`: arXiv / MathSciNet / zbMATH / DOI citations,
  `ProofImportClosureGate`.
- `polaris_domains.physics`: arXiv / INSPIRE-HEP / DOI citations,
  `SimulationDeterminismGate`.
- `polaris_domains.social`: DOI / SSRN / NBER citations,
  `InformedConsentGate`.
- `polaris_domains.eng`: DOI / arXiv / IEEE / ACM citations,
  `ArtefactSafetyGate`.
- `polaris_domains.default_registry()`: convenience builder that
  registers every built-in shell.
- New ActionKinds + bright lines: `BL-CLINICAL-PUBLISH`,
  `BL-INSTRUMENT-OPERATE`, `BL-SURVEY-DEPLOY`, `BL-DEPLOY-PROD`.
- `CitationStyle.parse` now returns the last capture group when one
  is present (so `PMID:1234` returns `1234`, not `PMID:1234`).

### Added — Phase 7: autonomous daemon + self-evolution + ResearchOps polish

- `polaris_daemon.TaskQueue`: file-backed priority queue persisted as
  JSONL with `pop_next`, `mark_done`, `mark_failed`, `requeue`,
  `cancel`, full disk replay.
- `polaris_daemon.Daemon`: synchronous tick-driven loop with bright-lined
  `start()` (`BL-DAEMON-START`), workflow registry, retry policy
  (`max_attempts`), idle policies (`SLEEP`, `HOUSEKEEPING`,
  `SELF_EVOLVE`) with optional callback, and `run_until_drained`.
- `polaris_skills.auto_creator`: pattern detector over `events.jsonl`,
  `propose_candidate` for rendering a candidate `SKILL.md`,
  `eval_candidate` held-out gate combining coverage / faithfulness
  / cross-model invariant, and bright-lined `promote_candidate`
  under `BL-PROMOTE-SKILL`.
- `polaris_ops.alerts.check_budget` + `BudgetAlert`: budget tracker
  wrapper that emits `BL-SPEND-OVER` via the bridge when the cap
  is exceeded.
- `polaris_ops.HandoffPackage.digest`: deterministic SHA-256 digest of
  the handoff envelope for collaborator handoff verification.

### Notes

- Test count: **360 across nine packages**, all passing under
  `python3 -m pytest packages` with `PYTHONPATH=packages/*/src`.
- `python3 -m ruff check packages` is clean.
- `python3 -m mkdocs build --strict` is clean.
- Total `BRIGHT_LINES` count: 20 (Phase 1 baseline was 7).
- Total `ActionKind` count: 30 (Phase 1 baseline was 17).

## [0.2.0] — Phase 1 core runtime + first workflow + eval harness (unreleased)

### Added — Phase 1a: agent loop + cross-model invariant + observability

- `polaris_core.models`: provider abstraction (`Model`, `ModelResponse`,
  `Usage`, `ToolCallRequest`), the `FamilyTag` taxonomy, and the
  `CrossModelPair` invariant that refuses same-family executor + reviewer
  pairs unless `allow_self_review=True` is set explicitly.
- `polaris_core.observability`: `HIREventKind` taxonomy of stable runtime
  events, JSONL `HIREmitter` with secret-masking redaction, and a
  per-session `CostLedger`.
- `polaris_core.tools`: `Tool` ABC, `ToolCall`/`ToolResult` value types,
  `EchoTool`, and `ToolRegistry` with structured failure dispatch.
- `polaris_core.loop`: synchronous `AgentLoop` driving the executor,
  optional reviewer, tool registry, observability sinks, and (in 1c)
  the bridge + hook bus.

### Added — Phase 1b: memory layer

- `polaris_core.memory.graph`: typed `NodeKind` and `EdgeKind`,
  `GraphNode`/`GraphEdge` value types, `ProgramGraph` JSONL store with
  append-only history and neighbour queries.
- `polaris_core.memory.wiki`: markdown + YAML-frontmatter `ResearchWiki`
  with deterministic emit/parse and tag search.
- `polaris_core.memory.reasoning_bank`: `ReasoningBank` with
  positive/negative signal accounting, score capping, and top-N
  retrieval.
- `polaris_core.memory.provenance`: append-only `ProvenanceLedger` with
  typed `Claim` and `Evidence`, persisted as JSONL.

### Added — Phase 1c: permissions + hooks

- `polaris_core.permissions`: research-specific `ActionKind` taxonomy,
  `PermissionMode` (NORMAL/STRICT/YOLO), `PermissionBridge` returning
  `PermissionVerdict.{ALLOW,ASK,DENY}`, and a fixed `BRIGHT_LINES`
  list (publish, mass-email, large-run, delete-primary, etc.) that
  always escalates regardless of mode.
- `polaris_core.hooks`: `HookKind` lifecycle, `Hook` ABC,
  `HookRegistry` dispatcher with veto short-circuit, and `ClaimGate`
  hook enforcing the provenance-presence invariant on every emitted
  claim.
- `AgentLoop` integration: optional `permission_bridge` + `hooks`
  parameters; tools opt into the bridge via `Tool.classify`;
  PERMISSION_DECISION + BRIGHT_LINE_ESCALATE HIR events emitted on
  every classified action.

### Added — Phase 1d: skill engine

- `polaris_skills`: `SkillManifest` parser for `SKILL.md`'s YAML
  frontmatter, recursive `discover()` walk, `SkillEngine` that
  optionally imports a sibling `tools.py` and registers any `Tool`
  subclasses into a `ToolRegistry`.

### Added — Phase 1e: polaris-cli REPL

- `polaris_cli`: the four-mode taxonomy (`AraMode`:
  `edit_automatically`, `ask_before_edits`, `plan_mode`, `auto_mode`),
  per-mode system prompts, `permission_mode_for()` mapping, and a
  heuristic `auto_mode` router (`classify_for_auto_mode`).
- `Session` class wiring models + bridge + hooks + loop + history
  per program directory; switches `PermissionMode` automatically with
  `set_mode()`.
- `SlashCommandRegistry` with built-in commands (`/help`, `/mode`,
  `/skills`, `/history`, `/quit`).
- `polaris` CLI entry point: `polaris --version`, `polaris --once "PROMPT"`,
  and (in TTY environments) an interactive REPL.

### Added — Phase 1f: first real workflow

- `polaris_skills.builtin.research_lit`: end-to-end literature-survey
  skill with `SKILL.md` + `tools.py` (`lit_search`, `lit_fetch`,
  `lit_summarise`, `lit_synthesize`, `lit_emit_claim`).
- `polaris_skills.workflows.lit_survey.run()`: orchestrator that wires
  the runtime, ClaimGate, and a deterministic `LiteratureCorpus`,
  then drives the agent loop end-to-end through the
  search → fetch → summarise → synthesise → emit-claim sequence with
  a cross-family reviewer audit.

### Added — Phase 1g: polaris-evals harness

- `polaris_evals`: deterministic faithfulness rubric (bag-of-words
  overlap), claim coverage scoring (sentence-level Jaccard), and a
  cross-model invariant check that walks the provenance ledger and
  reports same-family verdicts as violations.
- `polaris_evals.run_program_evals()`: combined harness that produces an
  `EvalReport` with per-metric pass/fail against operator-supplied
  `EvalThresholds`.

### Added — Documentation

- Roadmap pages for Phases 2-7 under `docs/research/`:
  `roadmap.md`, `p2-ml-domain.md`, `p3-writing-submission.md`,
  `p4-pre-research.md`, `p5-post-acceptance.md`,
  `p6-other-domains.md`, `p7-daemon.md`.
- mkdocs nav extended to mount the research roadmap.

### Notes

- `polaris-domains`, `polaris-mcp`, `polaris-daemon`, and `polaris-ops` packages
  remain Phase 0 stubs; they are populated in P2-P7 per the roadmap.
- Test count: 191 across the seven packages, all passing under
  `python3 -m pytest packages` with `PYTHONPATH=packages/*/src`.
- `mkdocs build --strict` continues to pass with the new research nav.

## [0.1.0] — Phase 0 scaffold (unreleased)

### Added

- Top-level project skeleton at `projects/polaris/`:
  `README.md`, `SOUL.md`, `CHANGELOG.md`, `Makefile`, `pyproject.toml`,
  `mkdocs.yml`, `.gitignore`, `LICENSE`, `requirements-docs.txt`.
- Eight empty package skeletons under `packages/`:
  `polaris-core`, `polaris-cli`, `polaris-daemon`, `polaris-domains`, `polaris-skills`,
  `polaris-evals`, `polaris-mcp`, `polaris-ops`. Each ships its own
  `pyproject.toml`, `README.md`, `src/<pkg>/__init__.py`, and
  `tests/test_smoke.py`.
- MkDocs Material documentation site under `docs/`:
  - Landing page (`index.md`).
  - Get Started stubs (`start/install.md`, `start/first-program.md`,
    `start/modes.md`).
  - Five foundational ADRs under `docs/concepts/adrs/` (ADR-001 through
    ADR-005).
  - Twenty architectural-block stubs under `docs/blocks/` (one per major
    component named in the plan).
  - How-To, Reference, and Research index stubs.
- Empty pytest suite that imports every package smoke-test successfully.
- `Makefile` targets: `install`, `install-dev`, `lint`, `typecheck`,
  `test`, `docs`, `docs-serve`, `clean`, `ci`.

### Notes

- No real research workflows ship yet — Phase 0 is exclusively
  scaffolding. The first real workflow (`research-lit`) ships in
  Phase 1f.
- `make ci` exits zero on the empty skeleton; this is the green
  baseline future phases must keep green.
