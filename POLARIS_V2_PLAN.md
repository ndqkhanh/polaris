# POLARIS — v2 Plan

> **Rename + most-powerful-version blueprint for the autonomous deep research agent currently called Polaris.**
>
> This document is the *forward-looking* plan synthesising every technique surfaced in the harness-engineering canon (`docs/151–166`, plus earlier chapters) into a phased v2 (P8–P20). It is not a refactor for its own sake — every phase below has a *named source*, a *measurable success criterion*, and a *bright-line gate* preserved from Polaris's existing discipline.
>
> Read with [`SOUL.md`](SOUL.md) (identity + invariants) and [`docs/research/roadmap.md`](docs/research/roadmap.md) (P0–P7 history) open in adjacent tabs.

---

## §0 — Naming: Polaris → POLARIS

### Recommendation

**Rename the project from `Polaris` to `Polaris`** (lowercase package prefix `polaris-*`).

### Rationale

| Criterion | Why Polaris fits |
|-----------|------------------|
| **Astronomical theme** | Matches the existing project naming pattern — *Lyra* (constellation), *Polaris* (constellation/altar), *Orion-code* (constellation), *Atlas-research* (titan). Polaris is the *single most prominent star* — the brightest in Ursa Minor. |
| **Mission fit** | Polaris is the **navigation guide** for travellers. Polaris/Polaris's mission is to be the user's research-program guide across multi-month, multi-domain programmes. The metaphor is exact. |
| **"Polymath" overlap** | Polaris's role as the fixed point of the night sky is structurally similar to a polymath research partner — *the one stable reference point that keeps long programmes aligned*. The fact that "POLARIS" also contains "POLY" is a happy bonus. |
| **Single distinctive word** | One word, four syllables, memorable, no awkward acronym. |
| **Low conflict in AI/agent space** | No major existing AI-agent product uses the name. (There are unrelated Polaris brands, but in the "autonomous research agent" niche the name is open.) |
| **Identity continuity** | The discipline (cross-model adversarial pair, bright-line gates, provenance, markdown-first skills, reproducibility ledger) carries forward unchanged. The *name* is what changes; the *Soul* persists. |

### Alternatives considered (and rejected)

| Candidate | Why not |
|-----------|---------|
| **Humboldt** | Excellent polymath-naturalist match (Alexander von Humboldt was *the* multi-domain field researcher), but four-syllable surname feels heavy for a CLI. Save for a different sub-component. |
| **Kepler** | Strong astronomy + pattern-discovery match, but already heavily reused (Kepler space telescope, Kepler.gl, multiple AI startups). Conflict-prone. |
| **Prometheus** | Knowledge-bringer myth fits perfectly, but already used by Prometheus monitoring (CNCF). High conflict. |
| **Noesis / Gnosis** | Greek for "intellectual perception / knowledge". Distinctive but obscure; harder to remember in casual usage. |
| **Chiron** | Wise-centaur-teacher angle. Strong fit for "research partner" framing. Held in reserve as a possible rename for the *reviewer* subagent role inside Polaris. |
| **Magellan** | Explorer metaphor. Decent fit, but European-colonial baggage; less neutral globally. |
| **Sagittarius / Cygnus / Cassiopeia / Aquila** | Also constellations, but either too long, too obscure, or weaker mission-fit. |
| **Sirius** | Brightest star; pun on "serious"; but Harry Potter / Sirius XM brand collisions. |

### Migration mechanics

The rename is mostly a global find-and-replace with a few semantic adjustments. Estimated effort: ~half a day of mechanical work + one PR for review.

```text
Code-side:
  packages/polaris-core      → packages/polaris-core
  packages/polaris-cli       → packages/polaris-cli
  packages/polaris-daemon    → packages/polaris-daemon
  packages/polaris-domains   → packages/polaris-domains
  packages/polaris-skills    → packages/polaris-skills
  packages/polaris-evals     → packages/polaris-evals
  packages/polaris-mcp       → packages/polaris-mcp
  packages/polaris-ops       → packages/polaris-ops
  polaris_core/, polaris_cli/, ... (Python module roots) similarly renamed.

Workspace identity:
  pyproject [project].name            "polaris-workspace" → "polaris-workspace"
  README.md, SOUL.md, mkdocs.yml      Polaris → Polaris (case-preserving)
  templates/*.md                       Polaris → Polaris references
  CHANGELOG.md                         Add §[0.8.0] header, freeze §[0.7.0] as final-Polaris entry

Bright-line registry (preserve verbatim, just retag):
  BL-DAEMON-START, BL-PUBLISH, BL-CAMERA-READY-SHIP, BL-RETRACTION,
  BL-DATASET-PII, BL-CHECKPOINT-PUBLISH, BL-PROMOTE-SKILL, BL-SPEND-OVER, ...
  → identical names, just owned by polaris-* packages.

Identity files:
  Replace "I am Polaris" in SOUL.md → "I am Polaris"
  Replace "Polaris is" in README.md / docs → "Polaris is"
  Keep all references to Lyra and ARIS unchanged (these are siblings, not Polaris itself).

Compatibility shim (transitional):
  packages/polaris-core/src/polaris_core_compat.py exposes the previous
  polaris_core public symbols as aliases for one minor version, deprecation
  warning emitted on import, removed in v2.1.0. Allows external consumers
  on Lyra-side to migrate at their own pace.
```

---

## §1 — Vision for v2

> **Polaris v2 is the bet that *the most powerful autonomous research agent* is the one that integrates every architectural insight from May 2026's research-agent canon, while keeping Polaris's existing discipline (cross-model adversarial review, structural provenance, bright-line gates, reproducibility ledger) verbatim.**

The thesis in one paragraph: Polaris P0–P7 already implements the *behavioural* spine of a senior-scientist research partner. What it lacks is the *substrate-level* upgrades that the May-2026 canon has identified as load-bearing — tiered memory architecture (MEMTIER), adversarial self-play skill construction (Ctx2Skill), parallel-reasoning-as-inner-skill with RLVR (HeavySkill), structurally separate verifier (Feynman), automated paper-to-MCP ingestion (Paper2Agent), zero-cost monitoring (Deep Researcher Agent), file-based fresh-context iteration (Ralph), case-bank soft-Q retrieval (Memento), and durable-execution orchestration (Temporal). Each of these has been independently *measured* to produce a step-function improvement; together they redraw what an open-source research agent can do in 2026.

### Position in the May-2026 landscape

| System | Strength Polaris should match or exceed |
|--------|------------------------------------------|
| **Feynman** ([155](../../docs/155-feynman-multi-agent-research-harness.md)) | Source-grounded outputs, mandatory Verifier, slug-keyed handoffs |
| **DeerFlow 2.0** ([163](../../docs/163-deer-flow-revisited-may-2026.md)) | IM channels, multi-runtime OAuth, sandbox tiers, Gateway API |
| **CrewAI** ([164](../../docs/164-crewai-multi-agent-framework.md)) | Crews + Flows duality, lean abstractions, docs-as-MCP |
| **Paper2Agent** ([162](../../docs/162-paper2agent-reimagining-papers-as-agents.md)) | Auto-conversion of papers to MCP-compatible tools |
| **Deep Researcher Agent** ([160](../../docs/160-deep-researcher-agent-24x7.md)) | Zero-cost monitoring, constant-size memory, $0.08/24h |
| **Ralph** ([165](../../docs/165-ralph-autonomous-loop.md)) | Fresh-context iteration, git-as-memory, autonomous coding |
| **MEMTIER** ([151–153](../../docs/151-memtier-why-flat-memory-breaks-at-72-hours.md)) | Tiered memory architecture closing the 14pp/72h degradation |
| **Ctx2Skill** ([154](../../docs/154-ctx2skill-self-evolving-context-skills.md)) | Adversarial self-play skill construction without external feedback |
| **HeavySkill** ([156](../../docs/156-heavyskill-parallel-reasoning-deliberation.md)) | Parallel reasoning + deliberation as portable / RLVR-trainable inner skill |
| **Memento** ([106–109](../../docs/106-memento-paper-theory.md)) | M-MDP soft-Q retrieval over case bank with cognitive weights |

Polaris v2's goal is to be the **superset** — *and* keep the bright-line/provenance discipline *and* the polymath domain shells *and* the daemon autonomy.

### Identity — what does NOT change

These are non-negotiable across every phase below; they preserve Polaris's Soul ([`SOUL.md`](SOUL.md)):

1. **Cross-model adversarial pair** — Executor and Reviewer must come from different families. New verification subagent (P11) does not bypass this.
2. **Provenance for every claim** — ClaimGate continues to refuse claim release without a ledger row.
3. **Bright-line gates always escalate** — publish / mass-email / delete-primary / large-run / camera-ready require human-in-the-loop, even at YOLO, even in daemon, even after rename.
4. **Skills are Markdown-first** — every new skill below ships as `SKILL.md` first; Python implementation second.
5. **Reproducibility by construction** — every emitted artefact carries an env-hash / seed / data-hash / commit / hardware manifest.

A sixth invariant is added in v2:

6. **Files are the durable substrate** — no in-context-only state for anything that must survive a single agent turn (per [157](../../docs/157-may-2026-synthesis-memory-and-skills.md), [165](../../docs/165-ralph-autonomous-loop.md)).

---

## §2 — Architecture overview (v2)

```
                                             ┌──────────────────────────────────────┐
                                             │  Surfaces (P14)                       │
                                             │  - polaris CLI (4-mode taxonomy)      │
                                             │  - Web UI (DeerFlow 2.0 style)        │
                                             │  - 6 IM channels (Telegram/Slack/     │
                                             │    Feishu/WeChat/WeCom/DingTalk)      │
                                             │  - Mobile companion (HUMAN_DIRECTIVE) │
                                             │  - Claude Code skill / VS Code ext    │
                                             │  - HuggingFace Space template         │
                                             └─────────────────┬─────────────────────┘
                                                               │
                                                               ▼
                                             ┌──────────────────────────────────────┐
                                             │  Gateway API (P14)                    │
                                             │  - LangGraph-compatible /api/         │
                                             │    langgraph/* paths                  │
                                             │  - LangSmith + Langfuse tracing       │
                                             │  - OAuth (Claude Code, Codex ACP,     │
                                             │    Anthropic, OpenAI, etc.)           │
                                             └─────────────────┬─────────────────────┘
                                                               │
                                                               ▼
   ┌──────────────────────────────────────────────────────────────────────────────────┐
   │  Orchestration (P15) — Crews + Flows duality                                       │
   │                                                                                    │
   │  Lead Agent (planner) ──┬── Crew (autonomous, role-based collaboration)           │
   │                         │     - Researcher / Reviewer / Writer / Verifier (P11)   │
   │                         │     - Domain experts (per shell)                         │
   │                         │     - HeavySkill K parallel thinkers + 1 deliberator    │
   │                         │                                                          │
   │                         └── Flow (deterministic, event-driven)                    │
   │                               - Compliance-heavy paths (CAMERA-READY, IRB,        │
   │                                 BL-DAEMON-START)                                  │
   │                               - Conditional branching for bright-line escalation  │
   └─────────────────┬─────────────────────────────────────┬─────────────────────────┘
                     │                                     │
                     ▼                                     ▼
   ┌───────────────────────────────────┐   ┌──────────────────────────────────────┐
   │ Inner-skill engine (P10)           │   │ Verifier subagent (P11)              │
   │  - HeavySkill: K=8, K^(1)=4        │   │  - Mandatory citation pass            │
   │  - Iterative deliberation up to 4   │   │  - URL-or-it-didn't-happen           │
   │  - Process-based reward (Qwen-PRM)  │   │  - Citation faithfulness checker     │
   │  - RLVR-trainable when hot          │   │  - Removed-Unsupported-Claims log    │
   └───────────────────────────────────┘   └──────────────────────────────────────┘
                     │                                     │
                     ▼                                     ▼
   ┌──────────────────────────────────────────────────────────────────────────────────┐
   │  Skills (P9) — multi-source skill construction + library                           │
   │                                                                                    │
   │  Existing: 19+ built-in skills (research-lit, experiment-lifecycle, draft-       │
   │            preprint, idea-triage, program-init, respond-to-reviews, …)             │
   │                                                                                    │
   │  New construction paths:                                                           │
   │  - Ctx2Skill self-play (Challenger / Reasoner / Judge / Proposer / Generator)     │
   │  - Cross-Time Replay for skill selection                                           │
   │  - Existing auto_creator (Phase 7) preserved, extended with Cross-Time Replay     │
   │  - HeavySkill skill-as-RLVR-training-data lifecycle                                │
   │                                                                                    │
   │  Quality gates: held-out eval suite, BL-PROMOTE-SKILL, faithfulness review        │
   └─────────────────┬─────────────────────────────────────┬─────────────────────────┘
                     │                                     │
                     ▼                                     ▼
   ┌───────────────────────────────────┐   ┌──────────────────────────────────────┐
   │  Memory (P8) — MEMTIER tiered      │   │  Case bank (P12) — Memento M-MDP     │
   │   - Episodic JSONL (per-day)        │   │   - Final-step (s_T, a_T, r_T) tuples │
   │   - Semantic facts (LLM-distilled)  │   │   - Soft-Q retrieval over (q, c)     │
   │   - Procedural skills (tier boost)  │   │   - Cognitive weights from outcomes  │
   │   - 5-signal retrieval engine       │   │   - Reward-thresholded writes        │
   │   - Two-stage scoping               │   │   - Failed cases as hard negatives    │
   │   - Cognitive weights from tools    │   │                                       │
   │   - LLM consolidation daemon        │   │  Existing ReasoningBank preserved as  │
   │   - Phase 3: dense + BM25 hybrid    │   │   the upper-tier pattern bank;        │
   │                                     │   │   Memento-style case bank lives below.│
   └───────────────────────────────────┘   └──────────────────────────────────────┘
                     │                                     │
                     └──────────────────┬──────────────────┘
                                        ▼
   ┌──────────────────────────────────────────────────────────────────────────────────┐
   │  Substrate                                                                         │
   │  - Permission Bridge (existing) — 20+ bright-line gates                            │
   │  - Hook bus + ClaimGate (existing) — every claim → ledger row                      │
   │  - Provenance Ledger (existing) — JSONL, immutable, per-claim                      │
   │  - Reproducibility ledger (existing) — recipe hash per artefact                    │
   │  - Cost discipline (P13) — zero-cost monitoring, prompt caching, minimal toolset   │
   │                            anti-burn cooldown, per-cycle cost ledger                │
   │  - MCP adapter (existing polaris-mcp, becomes polaris-mcp) — extends to expose         │
   │    locally-generated MCP servers from Paper2Agent ingestion (P12)                   │
   │  - Sandbox (P14) — Local / Docker / Kubernetes execution modes                     │
   │  - Durable execution (P20) — Temporal for multi-week/month research programmes     │
   └──────────────────────────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
   ┌──────────────────────────────────────────────────────────────────────────────────┐
   │  Domain shells (existing P6) — ml, biomed, math, physics, social, eng              │
   │  Each shell: evidence kinds, citation styles, ethics gates, bright lines           │
   │  v2 extension: legal-domain shell (optional), philosophical shell (optional)       │
   └──────────────────────────────────────────────────────────────────────────────────┘
```

### Package map

| Package (renamed) | Owns | New in v2 |
|-------------------|------|-----------|
| `polaris-core` | Loop, memory, perms, hooks, obs, skills | + MEMTIER memory tier, + cognitive weight loop, + case bank (Memento), + cost ledger |
| `polaris-cli` | Interactive REPL with 4-mode taxonomy | (mostly unchanged; new commands for ingest, replay, verify) |
| `polaris-daemon` | Long-running daemon + scheduler + bright-line gates | + Temporal-backed durable execution option, + zero-cost monitoring, + anti-burn cooldown |
| `polaris-domains` | Pluggable shells (ml, bio, math, physics, social, eng) | + optional shells (legal, philosophical) |
| `polaris-skills` | Built-in skill library | + HeavySkill, + Ctx2Skill self-play, + Verifier (Feynman) skills, + Memento case-retrieval skill |
| `polaris-evals` | Workflow + program eval harness | + AgentRun-72 protocol, + LongMemEval-S harness, + skill-quality dimensions |
| `polaris-mcp` | MCP adapter for external tools | + auto-ingestion of Paper2Agent-generated MCP servers, + OAuth flows |
| `polaris-ops` | ResearchOps (compute, IRB, collab, sponsor) | + cost-attribution dashboard, + LangSmith / Langfuse tracing |
| **NEW `polaris-ingest`** | Paper2Agent-style auto-conversion of research repos | Whole package new |
| **NEW `polaris-surfaces`** | Web UI + IM channels + mobile companion | Whole package new |
| **NEW `polaris-gateway`** | LangGraph-compatible API gateway | Whole package new |

---

## §3 — Phases 8 through 20

The phase numbering continues from Polaris's P0–P7. Each phase below is independently shippable; a P-list is **a contract** in Polaris's discipline (cf. existing `docs/research/roadmap.md`). Phases can be parallelised in implementation but sequenced by dependency in this document.

### P8 — MEMTIER memory upgrade

**Why now.** Polaris's existing memory (Program Graph, Research Wiki, ReasoningBank, Provenance Ledger) is filesystem-first JSONL/markdown — *good architecture* — but it does not implement the MEMTIER tiered structure or the 5-signal retrieval engine. The 14pp/72h tool-execution-success degradation that MEMTIER ([151](../../docs/151-memtier-why-flat-memory-breaks-at-72-hours.md)) measured on flat-Markdown memory will hit Polaris over multi-week research programmes too. P8 closes this.

**Source artefacts.** [`151-memtier-why-flat-memory-breaks-at-72-hours.md`](../../docs/151-memtier-why-flat-memory-breaks-at-72-hours.md), [`152-memtier-3-tier-architecture-and-retrieval.md`](../../docs/152-memtier-3-tier-architecture-and-retrieval.md), [`153-memtier-llm-distillation-and-the-three-invariants.md`](../../docs/153-memtier-llm-distillation-and-the-three-invariants.md).

**Concrete deliverables.**

```text
polaris-core/src/polaris_core/memory/
  episodic.py          # Episodic JSONL store (per-day files at
                       # ~/.polaris/workspace/<program>/memory/episodic/YYYY-MM-DD.jsonl)
  semantic.py          # Semantic facts tier (LLM-distilled, project-shared,
                       # tagged with origin agent + source session_ids)
  procedural.py        # Procedural skills tier (existing skill library,
                       # tier-boosted µ=1.4)
  cognitive_weight.py  # CW ∈ [-1, 1] per entry; updated at agent_end via
                       # Jaccard fallback (P8.0) → SGLang logprob attribution (P8.1)
  retrieval.py         # 5-signal scoring: w·[ϕ_sem, ϕ_bm25, ϕ_decay, ϕ_cw, ϕ_tier]
                       # default w₀ = [0, 0.35, 0.25, 0.25, 0.15]
                       # 14-day half-life; BM25 bypass at score > 2.0
  two_stage.py         # Stage 1: BM25 over semantic → top-5 session_ids
                       # Stage 2: episodic scoped to those sessions
  consolidation.py     # Async daemon: heuristic + LLM fact extraction (DeepSeek-V4-
                       # Flash class extractor), Jaccard dedup, tier promotion

polaris-core/src/polaris_core/hooks/
  before_prompt_build.py  # Inject top-k retrieved entries (300-token default
                          # budget, configurable up to 600 per ablation)
  agent_end.py            # Walk tool-call log, run attribution, update CW,
                          # trigger consolidation daemon (async)
```

**Migration mapping.** Existing data preserves via a one-shot ingestion job:

```text
existing ReasoningBank      → polaris-core memory.semantic (with tier boost)
existing ProgramGraph nodes → polaris-core memory.semantic (with origin tags)
existing Provenance Ledger  → unchanged (orthogonal substrate)
existing Research Wiki      → polaris-core memory.semantic (high-tier)
new Episodic stream         → polaris-core memory.episodic (going forward)
```

**Multi-agent isolation.** Existing Polaris *already* has cross-model executor/reviewer pairs. v2 adds:

- Episodic logs are agent-private by default (each subagent writes its own per-day JSONL).
- Semantic facts are project-shared (consolidation daemon promotes from any agent's episodic stream).
- Origin agent + source session_ids tagged on every semantic fact (provenance preserved).

**Phase 3 (P8.2 sub-phase): dense retrieval transition.** Once P8.0 (BM25 + signals) and P8.1 (logprob attribution) are stable, swap `ϕ_sem` from weight 0 to weight ~0.30 with a strict BM25 normalisation; this directly addresses the multi-session-synthesis (0.180) and temporal-reasoning (0.316) ceilings the MEMTIER paper diagnoses. Use ColBERTv2 or a dense-retrieval-from-research-corpus adapter via MCP.

**Bright-line gates added.** None — memory write/read is below the bright-line layer.

**Success criteria.**

- AgentRun-72 protocol score: *no more than 5pp* tool-execution-success degradation across 72h (vs MEMTIER's measured 14pp on flat memory).
- LongMemEval-S accuracy with Qwen2.5-7B-class generator on a consumer-GPU: ≥ 0.382 (matching the MEMTIER baseline).
- Single-session recall: ≥ 0.686 (matching MEMTIER's published value).
- Consolidation cost: ≤ $0.10 per 500 questions amortised.

---

### P9 — Ctx2Skill adversarial self-play skill construction

**Why now.** Polaris's existing `polaris_skills.auto_creator` (P7) detects repeating tool patterns and proposes skills, gated by `BL-PROMOTE-SKILL`. This is good but limited: it works on *observed traces*, not on *novel context documents*. P9 adds the Ctx2Skill multi-agent self-play loop ([154](../../docs/154-ctx2skill-self-evolving-context-skills.md)) so Polaris can construct skills from any technical document (paper, regulatory spec, technical manual) without external feedback or human supervision — and selects the most generalisable skill set across iterations via Cross-Time Replay.

**Source artefact.** [`154-ctx2skill-self-evolving-context-skills.md`](../../docs/154-ctx2skill-self-evolving-context-skills.md).

**Concrete deliverables.**

```text
polaris-skills/src/polaris_skills/ctx2skill/
  self_play_loop.py      # N=5 default iterations; M=5 tasks/iteration
  challenger.py          # Generates probing tasks + rubrics from context C
                         # conditioned on its own evolving skill set S^C
  reasoner.py            # Solves tasks using current skill set S^R
  judge.py               # Frozen-LM strict evaluator: per-rubric binary verdict
                         # MUST cross-family vs Reasoner (preserves Polaris invariant 1)
  proposer.py            # One per side; synthesises diagnoses across cases
                         # (cross-case, not per-case, to prevent skill bloat)
  generator.py           # One per side; materialises diagnosis into complete
                         # replacement skill set, preserving unrelated entries
  cross_time_replay.py   # Hard probe Q_h (lowest-rubric-pass-rate failures) +
                         # easy probe Q_e (fewest-rubric solves)
                         # Select i* = arg max (ρ_h(i) · ρ_e(i)) with Laplace smoothing

polaris-skills/src/polaris_skills/builtin/
  ctx2skill_construct/   # Main skill: invoke self-play loop on a context doc
                         # Inputs: context path, N, M
                         # Outputs: S*^R as a markdown SKILL.md (one or more files)
                         # Bright-line gate: BL-PROMOTE-SKILL preserved
```

**Integration with existing auto_creator.** The Phase-7 `auto_creator` continues to work on observed *trace patterns*. Ctx2Skill complements by working on *static context documents*. Both feed candidate skills into the same `BL-PROMOTE-SKILL` gate.

**Identity-preserving constraint.** The Judge and Reasoner *must* be different model families. The Challenger and Reasoner cross-condition only on outcomes (no information leak). The Proposer/Generator pair on each side is allowed to be the same family as its side (this is internal-policy work, not adversarial review).

**Bright-line gates added.** None new — `BL-PROMOTE-SKILL` already exists and gates the final skill commit.

**Success criteria.**

- CL-bench solving rate lift on GPT-4.1: ≥ +5.4 absolute points (matching Ctx2Skill paper's published value).
- Cross-Time Replay ablation cost (without it): ≥ −1.8 pp on GPT-4.1 (validating CTR's contribution).
- Generated skill quality on the 5-dimension judge (faithfulness, clarity, coverage, conciseness, structure): average ≥ 89.
- All generated skills pass `BL-PROMOTE-SKILL` faithfulness review before promotion.

---

### P10 — HeavySkill inner skill + RLVR pipeline

**Why now.** Polaris P0–P7 doesn't have a *parallel-reasoning-with-deliberation* skill internalised. For hard reasoning tasks (mathematical proofs, complex algorithm design, multi-step experimental decisions), this is the single largest under-exploited test-time-scaling lever. HeavySkill ([156](../../docs/156-heavyskill-parallel-reasoning-deliberation.md)) gives the recipe; RLVR makes it eventually weight-internal.

**Source artefact.** [`156-heavyskill-parallel-reasoning-deliberation.md`](../../docs/156-heavyskill-parallel-reasoning-deliberation.md).

**Concrete deliverables.**

```text
polaris-skills/src/polaris_skills/builtin/
  heavy_thinking/
    SKILL.md             # Activation conditions + parallel reasoning protocol +
                         # deliberation prompt + output constraints
                         # Same skill file works in Polaris CLI, Claude Code, OpenClaw
    workflow.py          # Two-stage Python workflow:
                         # Stage 1: K=8 (default 16 for hard) parallel agents
                         # Stage 2: K^(1)=4 deliberation samples
                         # Optional iterative deliberation up to N=4
    cache.py             # Serialised memory cache (pruned + shuffled trajectories)

polaris-skills/src/polaris_skills/training/
  rlvr_dataset.py        # Convert HeavySkill traces → RLVR training dataset
                         # (query, parallel trajectories, deliberation, gold verdict)
  gspo_trainer.py        # GSPO under VeRL-equivalent infrastructure
                         # Reward: HM@4-correct → +1, HM@4-wrong → -1
                         # K=8 stable; K=16 with sequence-length careful handling
```

**Integration.** HeavySkill is invoked by the Lead Agent when:

- The task is mathematical, code-competition, or otherwise verifiable.
- The Lead Agent's first-pass confidence is below a threshold.
- A skill or domain shell explicitly requests it.

**Cross-model invariant.** The K parallel thinkers can be the same family; the *deliberator* must be a different family from the thinkers (extends Polaris's adversarial-pair discipline to test-time-scaling).

**Bright-line gates added.** None new — heavy thinking is a reasoning amplifier, not a bright-line action.

**Success criteria.**

- LiveCodeBench HM@4 lift on GPT-OSS-20B-class model: 69.7% → ≥ 85.0% (matching HeavySkill paper).
- IFEval HM@4 lift on R1-Distill-Qwen-32B-class model: 35.7% → ≥ 65.0% (paper reports 69.3%).
- HM@4 frequently approaches Pass@K on frontier models (qualitative).
- RLVR fine-tune on a 7B-class model: HM@4 +5–10% in first 100 training steps.

---

### P11 — Verifier subagent (Feynman discipline)

**Why now.** Polaris's existing review pipeline is Reviewer-paired-with-Executor, which is excellent for *evaluative* work but doesn't enforce *citation-level provenance integrity* the way Feynman ([155](../../docs/155-feynman-multi-agent-research-harness.md)) does. The new Verifier subagent is structurally separate from the Reviewer and has *the authority to delete* unsourced claims. The discipline is the difference between "the Reviewer flagged a weakness" and "the Verifier removed an unsupported claim before delivery."

**Source artefact.** [`155-feynman-multi-agent-research-harness.md`](../../docs/155-feynman-multi-agent-research-harness.md).

**Concrete deliverables.**

```text
polaris-skills/src/polaris_skills/builtin/
  verifier/
    SKILL.md             # Markdown agent definition with frontmatter
                         # name: verifier
                         # thinking: medium
                         # tools: read, web_search, fetch_content, ...
                         # output: cited.md
    integrity_rules.md   # The 7 Feynman integrity commandments verbatim,
                         # encoded as prompt-level constraints:
                         # 1. Anchor every claim to a specific source
                         # 2. Verify every URL via fetch_content
                         # 3. Build numbered Sources section
                         # 4. Remove unsourced claims (do not just flag)
                         # 5. Verify meaning, not topic overlap
                         # 6. Refuse fake certainty (no "verified" without evidence)
                         # 7. Result provenance audit
    audit.py             # Removed-Unsupported-Claims log writer

polaris-core/src/polaris_core/orchestration/
  verifier_pass.py       # Strict-mode workflow integration:
                         # Writer → draft.md
                         # Verifier → cited.md (with authority to remove)
                         # If !verifier.passed: do NOT deliver; add to audit log

polaris-core/src/polaris_core/permissions/
  bright_lines.py        # New BL-VERIFIER-BYPASSED bright-line:
                         # Any path that delivers an externalised artefact
                         # WITHOUT a Verifier-cited.md hop must escalate to
                         # human approval in any non-yolo posture.
```

**Cross-model invariant.** The Verifier *must* be a different model family from both the Writer/Researcher and the Reviewer. This means in any non-trivial workflow we now have *three* independent model families: Executor, Reviewer, Verifier.

**Workflow integration.** Existing skills (`research-lit`, `draft-preprint`, `respond-to-reviews`, etc.) gain a mandatory Verifier hop:

```
research-lit:
   Researcher (executor model)
     → draft.md
     → Reviewer (cross-family) → review.md
     → Verifier (third family) → cited.md ← MUST PASS to release
     → final/<slug>.md + provenance.md sidecar
```

**Bright-line gates added.**

```
BL-VERIFIER-BYPASSED   # Any externalisable artefact must pass Verifier
                       # before release. Bypass requires explicit human approval.
```

**Success criteria.**

- Zero externalised artefacts without a `cited.md` Verifier pass.
- Citation faithfulness audit on a held-out sample of 100 program-graph claims: ≥ 95% true-supports-statement (vs typically 60–80% for raw LLM citation).
- Removed-Unsupported-Claims log shows non-zero removals on most realistic workloads.

---

### P12 — Paper2Agent ingestion: paper-to-MCP pipeline

**Why now.** Polaris's polymath thesis ("works across domains via pluggable shells") implies absorbing the methods of the literature. Paper2Agent ([162](../../docs/162-paper2agent-reimagining-papers-as-agents.md)) provides the recipe: scan tutorials in a paper's GitHub repo → execute them in an isolated env → extract analytical workflows as Python tools → package as MCP server → verify quality. P12 makes this a first-class Polaris capability, so any paper Polaris encounters can become a queryable tool inside the agent.

**Source artefact.** [`162-paper2agent-reimagining-papers-as-agents.md`](../../docs/162-paper2agent-reimagining-papers-as-agents.md).

**Concrete deliverables.**

```text
NEW PACKAGE: packages/polaris-ingest/
  pyproject.toml
  src/polaris_ingest/
    __init__.py
    cli.py                   # `polaris ingest <github_url>`
    pipeline.py              # 5-step orchestration
    agents/
      tutorial_scanner.md    # Conservative inclusion bias (Paper2Agent §Step 1)
      tutorial_executor.md   # Run each tutorial in isolated env
      tool_extractor.md      # Convert tutorials → Python modules
                             # MUST FOLLOW Discipline #10 (NEVER ADD PARAMETERS)
                             # MUST FOLLOW Discipline #6 (No mock data)
      mcp_packager.md        # Wrap tools as MCP server
      coverage_verifier.md   # pytest-cov + pylint analysis
      benchmark_extractor.md # Optional --benchmark mode (Paper2Agent §5)
    tools/
      isolated_env.py        # uv venv per paper repo
      notebook_runner.py     # Jupyter execution with output capture
      mcp_codegen.py         # Generate src/<repo>_mcp.py
      tool_extraction.py     # Extract tutorial sections → Python functions

polaris-mcp/src/polaris_mcp/
  paper_registry.py          # Registry of ingested papers and their MCP servers
  auto_load.py               # Polaris orchestrator can auto-load paper MCPs
                             # based on the active research program's domain
```

**Workflow.**

```bash
# User-driven ingestion
polaris ingest --github_url https://github.com/scverse/scanpy --domain bio
  → 30 min – 3 hr runtime
  → Output: src/scanpy_mcp.py + reports/
  → Registers in polaris-mcp paper_registry as "scanpy@v<commit>"
  → Available as MCP tool: scanpy.preprocess(adata), scanpy.cluster(adata), ...

# Daemon-driven ingestion (idle policy: bibliography-watch)
polaris-daemon picks up a citation from program graph, decides "should I have
this method as a tool?", invokes ingest under BL-INGEST-PAPER (new bright line).
```

**Integration with existing polaris-mcp.** The existing MCP adapter exposes external MCP servers as tools. P12 *generates new* MCP servers that the same adapter then exposes — no breaking change to the MCP layer.

**Discipline preservation.** The two non-negotiable rules from Paper2Agent's tool-extractor agent:

1. **Discipline #10 — NEVER ADD PARAMETERS NOT IN TUTORIAL.** Function calls must exactly match the tutorial. If `sc.tl.pca(adata)` is what the tutorial shows, do not add `n_comps`. This is what makes the extracted tool *faithful* to the paper's validated workflow.
2. **Discipline #6 — No mock data.** Never use synthetic data unless the tutorial itself did. Mock data invalidates the empirical guarantees of the paper.

These map onto Polaris's existing reproducibility-by-construction invariant.

**Bright-line gates added.**

```
BL-INGEST-PAPER         # Any auto-ingestion of a third-party repo (which runs
                        # arbitrary tutorial code in a sandbox) requires HITL
                        # confirmation in non-yolo postures.
BL-MCP-AUTO-EXPOSE      # Auto-loading a generated MCP into the active session
                        # requires explicit per-program approval.
```

**Success criteria.**

- Successful ingestion of 10 reference papers across the 6 domain shells (≥ 1 per shell) with all extracted tools passing pytest-cov ≥ 80% and pylint ≥ 7.0.
- Per-ingestion cost ≤ $20 (Paper2Agent published $15; we add 30% margin for verifier hops).
- Generated MCP server passes Verifier (P11) integrity audit.
- Hot-loaded paper MCPs measurably reduce literature-survey hallucination rate by ≥ 30% on a held-out 50-question benchmark.

---

### P13 — Cost discipline: zero-cost monitoring + minimal toolset audit

**Why now.** Polaris's existing daemon (P7) has idle policies but doesn't quantify cost or implement zero-cost monitoring. The Deep Researcher Agent ([160](../../docs/160-deep-researcher-agent-24x7.md)) demonstrates that cost discipline is the binding constraint for genuinely 24/7 autonomous operation: $0.08 per 24h cycle vs $1.60 for a naive polling agent. Polaris needs to internalise these patterns.

**Source artefact.** [`160-deep-researcher-agent-24x7.md`](../../docs/160-deep-researcher-agent-24x7.md).

**Concrete deliverables.**

```text
polaris-daemon/src/polaris_daemon/
  zero_cost_monitor.py       # During long-running work (training, builds, web
                             # crawls), detect state via OS-level events:
                             #   process liveness (kill -0)
                             #   GPU utilisation (nvidia-smi if applicable)
                             #   log-tail reads (tail -50)
                             # Invoke LLM only at state transitions.
                             # Default poll_interval: 900s (15 min)
  anti_burn.py               # Exponential backoff on consecutive-cycle failures
                             # Cap at 30 min cooldown
  cost_ledger.py             # Per-cycle cost breakdown matching Deep Researcher
                             # Agent's Table 2 format:
                             #   THINK / EXECUTE / MONITOR / REFLECT phases
                             #   tokens / calls / cost per phase
                             # Aggregate to per-program and per-day reports.

polaris-core/src/polaris_core/memory/
  bounded_constant.py        # Optional alternative memory mode for single-
                             # project deep iteration:
                             #   Tier 1: Brief (3K chars, immutable)
                             #   Tier 2: Log (2K chars, rolling, LRU compaction)
                             # Selectable per program via .polaris/config.yaml

polaris-core/src/polaris_core/tools/
  toolset_audit.py           # Audit existing skill tool counts against Deep
                             # Researcher Agent's 3–5 tools/worker target.
                             # Each tool definition adds ~200 tokens to every
                             # call. Audit report → recommended tool removals
                             # per skill.
```

**Two memory modes coexist.** Polaris v2 supports two memory architectures, selected per program:

- **`memory_mode: tiered`** (P8 MEMTIER): default for multi-month research programmes; unbounded with LLM-distilled tiers.
- **`memory_mode: bounded`** (P13 Deep Researcher Agent): for single-project deep iteration where weeks of work happen on one specific question; ~5K char hard cap.

The choice is a per-program config; users can switch later if their workload changes.

**Prompt caching.** Polaris already passes `memory.brief` as a within-cycle constant. Extend this to the system prompt + tool schemas + standing skill set with provider-side prompt caching (Anthropic, OpenAI, Bedrock all support it as of mid-2026).

**HUMAN_DIRECTIVE.md mechanism.** Adopt Deep Researcher Agent's mobile-friendly async human-in-the-loop:

```text
~/.polaris/programs/<program-slug>/HUMAN_DIRECTIVE.md
```

The daemon consumes this file at the start of each cycle with highest priority, archives it with a timestamp, and continues. Mobile companion apps (P14) write to this file.

**Bright-line gates added.**

```
BL-COST-CIELING         # Per-program monthly cost ceiling. Exceeding requires
                        # explicit re-authorisation. (Sister to existing
                        # BL-SPEND-OVER but at the program level rather than
                        # the daemon level.)
```

**Success criteria.**

- Average daemon cost in `bounded` memory mode + zero-cost monitoring: ≤ $0.10 per 24h cycle for non-training workloads.
- Tool-overhead reduction: existing skills audited; tool count reduced ≥ 30% on average without functionality loss.
- Anti-burn protection prevents > 5× cost spikes on failure cascades (validated by failure-injection tests).
- HUMAN_DIRECTIVE picked up within one cycle (≤ 15 min) with highest-priority handling.

---

### P14 — Operational integrations + surfaces (DeerFlow 2.0 patterns)

**Why now.** Polaris's existing CLI is excellent for power users but excludes mobile-first researchers, IM-driven workflows, and integration with other agent runtimes (Claude Code, Codex, Cursor). DeerFlow 2.0 ([163](../../docs/163-deer-flow-revisited-may-2026.md)) demonstrates the right surface stack for a "super agent harness." P14 adopts these patterns wholesale.

**Source artefact.** [`163-deer-flow-revisited-may-2026.md`](../../docs/163-deer-flow-revisited-may-2026.md).

**Concrete deliverables.**

```text
NEW PACKAGE: packages/polaris-gateway/
  pyproject.toml
  src/polaris_gateway/
    __init__.py
    api.py                   # FastAPI server
    langgraph_compat.py      # /api/langgraph/* compat surface so existing
                             # LangGraph clients can drive Polaris
    native.py                # /api/* native routes
    auth/
      claude_oauth.py        # Claude Code OAuth integration
      codex_acp.py           # OpenAI Codex CLI ACP adapter
      anthropic.py, openai.py, openrouter.py, ...
    tracing/
      langsmith.py
      langfuse.py
      both_providers.py      # Send to both simultaneously
    sandbox/
      local.py
      docker.py              # Default for production
      kubernetes.py          # Via provisioner service for multi-tenant

NEW PACKAGE: packages/polaris-surfaces/
  pyproject.toml
  src/polaris_surfaces/
    web/                     # Next.js / Astro web UI
      pages/
      components/
      api_client.ts
    channels/
      telegram.py            # Bot API long-polling
      slack.py               # Socket Mode
      feishu.py              # WebSocket
      wechat.py              # Tencent iLink long-polling
      wecom.py               # WebSocket
      dingtalk.py            # Stream Push WebSocket
    mobile/
      ios/                   # Native or Expo client
      android/
      shared_protocol.py     # HUMAN_DIRECTIVE write + cycle-status read

# Setup wizard + diagnostic doctor
polaris-cli/src/polaris_cli/
  setup_wizard.py            # Interactive: LLM provider, search, sandbox,
                             # tracing, channels, OAuth integrations
  doctor.py                  # `polaris doctor` — verifies installation,
                             # config validity, model API reachability,
                             # sandbox readiness, MCP servers, channel auth
```

**Per-channel session config.** Each IM channel can have per-user session settings (extending Polaris's existing posture system):

```yaml
channels:
  telegram:
    enabled: true
    bot_token: $TELEGRAM_BOT_TOKEN
    session:
      assistant_id: lead_agent
      context:
        thinking_enabled: true
      users:
        "user-id-1":
          assistant_id: vip-research-agent  # Higher recursion, more skills
          context:
            subagent_enabled: true
```

**Deployment sizing guidance.** Adopt DeerFlow 2.0's explicit hardware-requirement table (file [163](../../docs/163-deer-flow-revisited-may-2026.md) §Deployment Sizing) verbatim, customised to Polaris workloads.

**Bright-line gates added.**

```
BL-CHANNEL-INVITE        # Adding a new IM-channel to a program (e.g., adding a
                         # Slack workspace) requires HITL.
BL-PUBLIC-DEPLOY         # Deploying Polaris on a publicly-accessible HuggingFace
                         # Space or similar (which exposes the gateway API to the
                         # internet) is a bright-line.
```

**Success criteria.**

- All 6 IM channels working end-to-end with a "hello research" round-trip test.
- LangGraph-compatible API surface passes the existing LangGraph client test suite.
- `polaris doctor` catches and explains 100% of common setup failures (dependency missing, API key invalid, sandbox not configured, MCP server unreachable).
- Web UI supports the existing 4-mode CLI taxonomy (edit_automatically, ask_before_edits, plan_mode, auto_mode).

---

### P15 — CrewAI Flows for compliance-heavy workflows

**Why now.** Polaris's existing skills are largely *Crew-style* (autonomous role-based collaboration). Some skills, however, would benefit from CrewAI-style *Flows* (deterministic event-driven control): camera-ready submission, IRB workflows, large-batch experiment runs, BL-DAEMON-START orchestration. CrewAI ([164](../../docs/164-crewai-multi-agent-framework.md)) demonstrates the duality and how it's composed.

**Source artefact.** [`164-crewai-multi-agent-framework.md`](../../docs/164-crewai-multi-agent-framework.md).

**Concrete deliverables.**

```text
polaris-skills/src/polaris_skills/flows/
  camera_ready.py            # Existing camera-ready skill rewritten as a Flow:
                             #   step1: anonymity_review
                             #   step2: claim_coverage_review
                             #   step3: BL-CAMERA-READY-SHIP gate
                             #   step4: submission
                             # Each step has explicit pass/fail and conditional
                             # branching. Auditable from end to end.
  irb_workflow.py            # IRB submission as a Flow with explicit branches
                             # for reviewer comments, revisions, approval.
  large_run_orchestration.py # BL-LARGE-RUN-START gated Flow that breaks an
                             # experiment into pre-approved-budget chunks.
  daemon_startup.py          # BL-DAEMON-START Flow with explicit pre-flight
                             # checks (reproducibility ledger, budget cap,
                             # bright-line policy posture, OAuth health).

polaris-core/src/polaris_core/orchestration/
  crew_or_flow.py            # Lead agent decides per-task: open-ended → Crew,
                             # compliance / structured → Flow.
                             # Flows can dispatch to Crews; Crews cannot dispatch
                             # to Flows (Flows enforce structural gates).
```

**Backwards compat.** Existing skills continue to work as Crews. The Flow rewrite is *opt-in* per skill and limited to skills where compliance / determinism matters more than autonomy.

**Bright-line gates added.** None new — Flows give cleaner integration with existing bright-line gates (BL-CAMERA-READY-SHIP, BL-LARGE-RUN-START, BL-DAEMON-START).

**Success criteria.**

- All bright-line-gated skills have Flow implementations.
- Audit trail per Flow execution: every step, every decision branch, every gate evaluation logged with model family + verdict + timestamp.
- Compliance-mode workflows can be replayed deterministically given the same inputs (reproducibility ledger).

---

### P16 — Ralph fresh-context loop for coding subtasks

**Why now.** Polaris's experiment-lifecycle and code-producing skills can run for hours. Long agent sessions degrade context. Ralph ([165](../../docs/165-ralph-autonomous-loop.md)) demonstrates that *fresh-context iterations + git-as-memory* is dramatically more robust than long-session approaches for coding work. P16 makes Ralph-style execution available as an option for code-producing skills.

**Source artefact.** [`165-ralph-autonomous-loop.md`](../../docs/165-ralph-autonomous-loop.md).

**Concrete deliverables.**

```text
polaris-skills/src/polaris_skills/loops/
  ralph_runner.py            # Generic Ralph-pattern runner:
                             # Each iteration spawns a fresh executor instance
                             # with prompt = SKILL.md + PRD context.
                             # Memory persists via:
                             #   - git commit history
                             #   - progress.txt (Codebase Patterns + iter log)
                             #   - prd.json (structured story list)
                             # Stop signal: <promise>COMPLETE</promise>
  prd_format.py              # Structured PRD JSON:
                             #   {project, branchName, description,
                             #    userStories: [{id, title, description,
                             #                   acceptanceCriteria, priority,
                             #                   passes, notes}]}

polaris-skills/src/polaris_skills/builtin/
  experiment_lifecycle/      # P2 skill extended:
    ralph_mode.py            # Optional Ralph-mode for experiment iteration:
                             # each "experiment cycle" = fresh executor instance,
                             # PRD = experiment plan, stories = hyperparameter
                             # configurations to try.
                             # Rationale: long experimental loops benefit from
                             # context resets; the lab notebook (P2) plays the
                             # role of progress.txt / prd.json.
```

**Identity preservation.** Ralph runs `--dangerously-allow-all` style autonomy. Polaris does NOT bypass bright-lines; Ralph-mode within Polaris still routes side effects through the Permission Bridge. The fresh-context advantage is preserved; the bright-line discipline is preserved.

**Bright-line gates added.** None new.

**Success criteria.**

- Existing experiment-lifecycle skill in Ralph mode completes ≥ 50 sequential experiments without context-degradation behaviour break.
- git commits per Ralph iteration cleanly bisectable (one commit ≈ one acceptance criterion).
- Stop signal `<promise>COMPLETE</promise>` triggers proper handoff to Reviewer + Verifier downstream.

---

### P17 — Memento case-bank: soft-Q retrieval over (s_T, a_T, r_T)

**Why now.** Polaris's existing ReasoningBank stores patterns / lessons. Memento ([106–109](../../docs/106-memento-paper-theory.md), [109](../../docs/109-memento-results-and-harness.md)) provides a stronger formalism: an M-MDP whose state is augmented with a case bank, where the *policy improvement* step is rewriting memory and the *policy evaluation* step is retrieval. This sits naturally underneath the existing ReasoningBank as a quantitative substrate.

**Source artefact.** [`106-memento-paper-theory.md`](../../docs/106-memento-paper-theory.md), [`107-memento-cbr-memory.md`](../../docs/107-memento-cbr-memory.md), [`108-memento-codebase-mcp.md`](../../docs/108-memento-codebase-mcp.md), [`109-memento-results-and-harness.md`](../../docs/109-memento-results-and-harness.md).

**Concrete deliverables.**

```text
polaris-core/src/polaris_core/memory/
  case_bank.py               # Final-step (s_T, a_T, r_T) tuples on disk
  retriever.py               # Two implementations:
                             #   non_parametric: dense embedding similarity
                             #   parametric: dual-encoder trained contrastively
                             # Returns top-K via softmax(Q̂(q, c) / α)
                             # K=4 is the empirical sweet spot per Memento §3.4
  memory_writer.py           # Reward-thresholded writes:
                             #   only successful (or high-reward) trajectories
                             # Failed-case retention as hard negatives
                             # Updates cognitive weights from outcomes
  retriever_trainer.py       # Re-train parametric retriever periodically on
                             # accumulated positives/negatives
```

**Hierarchy with existing memory.** Polaris ends up with a layered memory:

```
1. Episodic JSONL (per-day, per-agent, agent-private)        [P8 MEMTIER]
2. Semantic facts (project-shared, LLM-distilled)            [P8 MEMTIER]
3. Procedural skills (markdown SKILL.md library)             [existing P1]
4. Case bank (final-step tuples for soft-Q retrieval)        [P17 Memento]
5. ReasoningBank (high-level patterns / strategies)          [existing P1]
6. Program graph (entities, papers, ideas, claims)           [existing P1]
7. Provenance ledger (immutable per-claim audit trail)       [existing P1]
8. Reproducibility manifests (per-artefact recipe hashes)    [existing P1]
```

The case bank lives between *episodic events* and *patterns*: it's where successful episodes are *consolidated for retrieval*, not just summarised for posterity.

**Cognitive weight unification.** P8's cognitive weights and P17's outcome-based case-bank rewards share the same `cognitive_weight ∈ [-1, 1]` schema. The attribution loop runs once per agent_end and updates both substrates.

**Bright-line gates added.** None new.

**Success criteria.**

- Memento-style benchmarks: GAIA Pass@3 top-1 ≥ 87% (matching Memento paper baseline) with the deep-research instantiation.
- DeepResearcher F1 ≥ 66.6 (matching paper baseline).
- Out-of-distribution lift: +4.7 pp vs no-case-bank baseline (matching paper's published OOD benefit).
- Retriever K=4 confirmed as optimum on a held-out validation set.

---

### P18 — Test-time scaling: Tree-of-Thoughts / LATS for hardest reasoning

**Why now.** P10 covers parallel-then-deliberate (HeavySkill). For the very hardest reasoning tasks (mathematical proofs, multi-step algorithm design with exploration), the right primitive is *search over a tree of thought trajectories with explicit value functions* — Tree of Thoughts ([15](../../docs/15-tree-of-thoughts-lats.md)) and LATS. P18 adds these as advanced inner skills available to mathematicians and proof-assistant workflows.

**Source artefact.** [`15-tree-of-thoughts-lats.md`](../../docs/15-tree-of-thoughts-lats.md), with [`97-qwen-prm.md`](../../docs/97-qwen-prm.md) for process-reward modelling.

**Concrete deliverables.**

```text
polaris-skills/src/polaris_skills/builtin/
  tree_search_thinking/
    SKILL.md
    bfs.py                   # BFS over thought tree with value-function pruning
    dfs.py                   # DFS variant
    lats.py                  # Language Agent Tree Search (Yao et al.) integrating
                             # value function + reflection
    process_reward.py        # Qwen-PRM-style process reward model
  proof_assistant/
    SKILL.md                 # Domain-specialised: math shell only
    sketch_then_search.py    # Generate proof sketch → search elaborations
                             # ProofImportClosureGate (existing) preserved
```

**Activation.** TreeSearch and LATS skills activate only when:

- Task is in math/physics/algorithm-design domain shells.
- HeavySkill (P10) HM@4 has run and HP@4 *exceeds* P@K substantially (signal that deeper search would help).
- The active program has explicitly enabled `inner_skills.tree_search_enabled: true`.

**Cost discipline.** Tree search is *expensive*. Per-program budget caps (BL-COST-CIELING from P13) bound the spend.

**Bright-line gates added.** None new.

**Success criteria.**

- Provable ≥ +5pp lift on a held-out hard-math benchmark (e.g., MiniF2F, MATH hard subset) vs HeavySkill alone.
- Search budget bounded — never exceed `tree_search_max_nodes` (default 256).
- Reduces to HeavySkill (no tree expansion) when value-function indicates "no path looks better than another" (signal that deeper search won't help).

---

### P19 — Knowledge-graph substrate for cross-program memory

**Why now.** Polaris's existing program graph is per-program. As Polaris accumulates programs over months/years, *cross-program knowledge* becomes valuable: "who else has worked on this technique?", "what papers cite this assumption?", "is this experiment a duplicate of one we ran 6 months ago?". Knowledge graphs ([128](../../docs/128-knowledge-graphs-as-substrate.md), [129](../../docs/129-kg-rag-hybrid-retrieval.md)) provide the right substrate.

**Source artefact.** [`128-knowledge-graphs-as-substrate.md`](../../docs/128-knowledge-graphs-as-substrate.md), [`129-kg-rag-hybrid-retrieval.md`](../../docs/129-kg-rag-hybrid-retrieval.md), [`130-distributed-sql-as-agent-memory.md`](../../docs/130-distributed-sql-as-agent-memory.md).

**Concrete deliverables.**

```text
polaris-core/src/polaris_core/memory/
  knowledge_graph.py         # Typed entity graph spanning all programs:
                             #   entities: Paper, Idea, Experiment, Claim,
                             #             Researcher, Method, Dataset, Tool
                             #   relations: cites, builds_on, contradicts,
                             #              authored_by, used_dataset, ...
                             # Storage: SQLite first (file-based, durable);
                             #          can swap to Neo4j or Memgraph later.
  kg_extractor.py            # LLM-based entity/relation extraction during
                             # consolidation daemon (P8). Extracts from
                             # episodic + semantic tier.
  kg_retrieval.py            # Hybrid retrieval: BM25 / dense + KG traversal.
                             # When retrieving "papers relevant to X", also
                             # surface papers that share authors / cite same
                             # methods / contradict known claims.
```

**Why SQLite first.** Per [130](../../docs/130-distributed-sql-as-agent-memory.md), distributed SQL gives the right primitives (joins, transactions, indexes) without operational overhead at small scale. Polaris's program-graph-on-disk fits SQLite naturally. Migrate to a graph DB only when KG size warrants it.

**Bright-line gates added.** None new.

**Success criteria.**

- KG covers all programs Polaris has run; ≥ 100% of Provenance Ledger claims have at least one KG entity.
- Hybrid retrieval lifts multi-session-synthesis score on AgentRun-72 by ≥ 10pp vs P8 BM25-only.
- Cross-program duplicate detection: catch ≥ 95% of "this experiment is a duplicate of one from 6 months ago" cases on a curated test set.

---

### P20 — Temporal as durable execution substrate

**Why now.** Polaris programmes can run for weeks or months. Process crashes, machine reboots, deploys, and rate-limit-induced retries are inevitable on those timescales. Temporal ([150](../../docs/150-temporal-durable-execution-substrate.md)) provides the canonical *durable execution* substrate: workflow code is replay-safe, activities are retried automatically, multi-day waits cost zero compute, and inspection/intervention via signals + queries is built in.

**Source artefact.** [`150-temporal-durable-execution-substrate.md`](../../docs/150-temporal-durable-execution-substrate.md).

**Concrete deliverables.**

```text
polaris-daemon/src/polaris_daemon/
  durable/
    temporal_client.py       # Connection to Temporal cluster (self-hosted or
                             # Temporal Cloud)
    workflows.py             # Polaris programmes as Temporal workflows:
                             # @workflow class ResearchProgram:
                             #   def run(self, brief, …):
                             #     while not done:
                             #       plan = await self.think_activity(...)
                             #       result = await self.execute_activity(...)
                             #       await self.reflect_activity(...)
                             # Activities = side-effecting work
                             # Workflow body = deterministic orchestration
    activities.py            # Each LLM call, tool call, file write is an
                             # activity with retry policy + heartbeat
    signals.py               # External signals to running programmes:
                             # signal_human_directive(workflow_id, directive)
                             # signal_pause(workflow_id)
                             # query_status(workflow_id) -> phase, last metric

polaris-cli/src/polaris_cli/
  durable_cmds.py            # `polaris program list` (running programmes)
                             # `polaris program signal <id> --human-directive "..."`
                             # `polaris program describe <id>` (replays event history)
                             # `polaris program cancel <id>` (graceful with cleanup)
```

**Compatibility with P13 zero-cost monitoring.** Zero-cost monitoring lives *inside* a Temporal activity (the `monitor_training` activity emits no LLM-cost beats during its body and only *returns* when the OS-level event fires). Temporal handles the "what if this activity runs for 8 hours" case natively — it doesn't poll, it just suspends.

**Use only when warranted.** Temporal-backed durable execution is opt-in per programme. For short programs and CLI-driven runs, the existing daemon (P7) is fine. For multi-week programmes — `program-init` (P4) of a real research programme — Temporal is recommended.

**Bright-line gates added.**

```
BL-PROGRAM-RESUME-AFTER-DEPLOY    # Resuming a programme after a runtime upgrade
                                  # whose semantics changed (workflow code is
                                  # versioned via workflow.getVersion()) requires
                                  # explicit confirmation.
BL-LONG-RUNNING-PROGRAM-START     # Starting a programme that's expected to run
                                  # > 30 days requires HITL (already partially
                                  # covered by BL-DAEMON-START; this tightens
                                  # the timescale).
```

**Success criteria.**

- A simulated worker crash mid-programme: programme resumes from event history with no progress loss.
- A 30-day deployment without manual intervention completes ≥ 95% of planned cycles.
- Cost of suspension: zero LLM tokens, zero compute beyond Temporal's normal book-keeping.

---

## §4 — Cross-cutting upgrades

A few enhancements span multiple phases:

### Logbook discipline

Adopt Feynman's [`CHANGELOG.md` as workspace lab notebook](../../docs/155-feynman-multi-agent-research-harness.md) pattern *plus* Ralph's [progress.txt with Codebase Patterns top-section](../../docs/165-ralph-autonomous-loop.md) pattern. Polaris's existing CHANGELOG.md is already release-notes-style; add a per-program lab notebook at `~/.polaris/programs/<slug>/LAB_NOTEBOOK.md`. Daemon mode appends entries; CLI displays last-N entries on resume.

### Slug-keyed everything

Adopt Feynman's slug discipline. Every program, every research artefact, every plan, every draft is keyed by a 5-word-max hyphenated slug derived from the program description. No more generic names; concurrent programmes never collide. (Cf. [155](../../docs/155-feynman-multi-agent-research-harness.md) §slug-based artefact convention.)

### Skills as SKILL.md → RLVR training data

Across P9 (Ctx2Skill), P10 (HeavySkill), P11 (Verifier), P12 (Paper2Agent ingestion), all generated skills are first-class Markdown artefacts. The Phase-7 `auto_creator` already produces SKILL.md files. The new pipeline:

```
SKILL.md → in-context use → invocation traces → RLVR training data
                                                  → fine-tune on a 7B base
                                                  → skill internalised
                                                  → SKILL.md retired from prompt
```

This is the migration thesis of [157](../../docs/157-may-2026-synthesis-memory-and-skills.md). Polaris ships a tooling helper to mint training data from any skill's invocation traces.

### Two-substrate observability

LangSmith *and* Langfuse simultaneously (P14). Cost ledger (P13) feeds both. Provenance Ledger feeds neither (it's the immutable claim audit substrate). Memory cognitive-weight changes feed an observability-only stream (no decisions made on it; it's a debugging signal).

### Identity resilience under rename

The [`SOUL.md`](SOUL.md) file is what every session reads first. After rename, it says "I am Polaris" and the discipline is preserved verbatim. The five existing invariants + the sixth ("files are the durable substrate") are encoded as constants in `polaris-core/src/polaris_core/identity/invariants.py` so prompts can reference them by symbolic name rather than re-stating them per skill.

---

## §5 — Migration sequencing

The 13 phases (P8–P20) are not independent — some have hard dependencies. The recommended sequencing:

```
                 P8 — MEMTIER tiered memory
                  ↓                ↘
           P9 — Ctx2Skill       P11 — Verifier subagent
                  ↓                ↘
       P10 — HeavySkill RLVR    P13 — Cost discipline
              ↓
     P14 — Operational integrations + surfaces  ──── P15 — CrewAI Flows
              ↓                                                ↓
     P12 — Paper2Agent ingestion ── (depends on P14 sandbox)   ↓
              ↓                                                ↓
     P16 — Ralph fresh-context loop                            ↓
              ↓                                                ↓
     P17 — Memento case-bank ───────────────────────────────────
              ↓
     P19 — KG substrate (depends on P8 + P17)
              ↓
     P18 — Tree-search inner skills (optional; math/physics shells only)
              ↓
     P20 — Temporal durable execution (recommended for long programmes)
```

### Phase-to-month estimate

Assuming a small-team build (2-3 senior engineers):

| Phase | Estimate | Notes |
|-------|----------|-------|
| P8 (MEMTIER) | 4–6 weeks | Largest single chunk; substrate-level |
| P9 (Ctx2Skill) | 3–4 weeks | Multi-agent self-play loop |
| P10 (HeavySkill) | 2–3 weeks | Plus 4–8 weeks for RLVR if ambitious |
| P11 (Verifier) | 2–3 weeks | Workflow integration is the main work |
| P12 (Paper2Agent) | 4–6 weeks | New package; isolated env infrastructure |
| P13 (cost discipline) | 2–3 weeks | Audit + zero-cost monitor |
| P14 (surfaces + gateway) | 6–8 weeks | New packages; web UI is the long pole |
| P15 (CrewAI Flows) | 2–3 weeks | Refactor of existing skills |
| P16 (Ralph loop) | 1–2 weeks | Generic runner is small |
| P17 (Memento case-bank) | 3–4 weeks | Trainer needs care |
| P18 (Tree search) | 2–3 weeks | Depends on P10 maturity |
| P19 (KG substrate) | 4–5 weeks | Schema design + extractor |
| P20 (Temporal) | 3–4 weeks | Workflow refactor + deployment |
| **Total** | **38–54 weeks (~9–13 months)** | Many phases parallelisable |

A two-engineer team with focused execution can ship the critical path (P8 + P11 + P12 + P13 + P14) in ~6 months and have an operationally-superior Polaris v2.0. Remaining phases (P9 / P10 / P15–P20) ship in v2.1 / v2.2 incremental releases.

---

## §6 — Risk register

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Complexity creep — too much surface for a small team | High | High | Sequence tightly; ship critical path first; gate each phase on success criteria |
| Memory architecture mismatch (P8 + P17 tension) | Medium | Medium | Clear hierarchy doc (this §3); shared cognitive-weight schema; integration tests across tiers |
| Cost runaway from RLVR training (P10) | Medium | Medium | RLVR in P10.1 sub-phase only; bounded compute budget per training run; opt-in per program |
| Multi-agent coordination fragility (P9 + P11 + P15) | Medium | High | Cross-model invariant strictly enforced; file-based handoffs default; independent Verifier |
| Identity drift through rename | Low | High | Invariants encoded as symbols (`polaris-core/identity/invariants.py`); SOUL.md reviewed every release |
| Temporal operational overhead (P20) | Low | Medium | Opt-in per program; Temporal Cloud option for teams without ops capacity |
| Paper2Agent malicious-repo execution (P12) | Medium | Critical | All ingestion in P14 sandboxes (Docker default; K8s for multi-tenant); BL-INGEST-PAPER bright-line; dry-run discipline (Discipline #6 from Paper2Agent) |
| Verifier overzealous removal of valid claims (P11) | Medium | Medium | Removed-Unsupported-Claims log allows post-hoc human review; Verifier's "removed" decisions can be appealed to a different-family second pass |
| Skills proliferation without quality (P9 + P12) | High | Medium | BL-PROMOTE-SKILL gate preserved; held-out eval suite required; skills audit dashboard in polaris-ops |
| Bright-line bypass via new gates | Low | Critical | All new bright-lines reviewed against existing 20+ before merge; daemon mode rejects undeclared gates |

---

## §7 — Success criteria for v2.0 release

The v2.0 release ships when:

1. **P8 (MEMTIER) lands**: AgentRun-72 ≤ 5pp degradation; LongMemEval-S ≥ 0.382.
2. **P11 (Verifier) lands**: zero externalised artefacts without a `cited.md` Verifier pass; faithfulness audit ≥ 95%.
3. **P12 (Paper2Agent) lands**: 10 papers ingested across 6 shells; per-ingestion cost ≤ $20.
4. **P13 (cost discipline) lands**: daemon cycle ≤ $0.10/24h in bounded mode; ≥ 30% tool-overhead reduction.
5. **P14 (surfaces + gateway) lands**: 6 IM channels; LangGraph compat; doctor-passing setup wizard.

P9 / P10 / P15 / P16 / P17 / P18 / P19 / P20 ship in v2.1+ patches, in priority order.

The release statement: *"Polaris v2.0 is the most powerful open-source autonomous deep research agent: it integrates the May-2026 architectural canon (MEMTIER tiered memory, Feynman verifier discipline, Paper2Agent ingestion, Deep Researcher Agent cost monitoring, DeerFlow 2.0 surface stack) on top of Polaris's already-mature behavioural spine (cross-model adversarial review, structural provenance, bright-line gates, reproducibility ledger, polymath domain shells). It runs autonomously across multi-month research programmes at sustainable cost, builds its own skills via adversarial self-play, ingests the literature as MCP-callable tools, and never lets an unsourced claim leave its hands."*

---

## §8 — Reading list (in order, for someone implementing this plan)

A *minimum* reading list for an engineer joining the Polaris v2 effort:

1. [`SOUL.md`](SOUL.md) — Polaris's identity and invariants.
2. [`docs/research/roadmap.md`](docs/research/roadmap.md) — Polaris P0–P7 history (what already exists).
3. [`../../docs/157-may-2026-synthesis-memory-and-skills.md`](../../docs/157-may-2026-synthesis-memory-and-skills.md) — the migration thesis (memory + skills as trainable substrates).
4. [`../../docs/166-research-agent-frameworks-synthesis.md`](../../docs/166-research-agent-frameworks-synthesis.md) — research-agent framework landscape; the build-vs-buy-vs-fork decision tree.
5. [`../../docs/151-memtier-why-flat-memory-breaks-at-72-hours.md`](../../docs/151-memtier-why-flat-memory-breaks-at-72-hours.md) → [`152`](../../docs/152-memtier-3-tier-architecture-and-retrieval.md) → [`153`](../../docs/153-memtier-llm-distillation-and-the-three-invariants.md) — MEMTIER trilogy (P8 source).
6. [`../../docs/154-ctx2skill-self-evolving-context-skills.md`](../../docs/154-ctx2skill-self-evolving-context-skills.md) — Ctx2Skill (P9 source).
7. [`../../docs/155-feynman-multi-agent-research-harness.md`](../../docs/155-feynman-multi-agent-research-harness.md) — Feynman (P11 source).
8. [`../../docs/156-heavyskill-parallel-reasoning-deliberation.md`](../../docs/156-heavyskill-parallel-reasoning-deliberation.md) — HeavySkill (P10 source).
9. [`../../docs/158-deep-research-agents-survey-huang-et-al.md`](../../docs/158-deep-research-agents-survey-huang-et-al.md) → [`159`](../../docs/159-deep-research-survey-zhang-et-al.md) — DR-agent surveys (vocabulary).
10. [`../../docs/160-deep-researcher-agent-24x7.md`](../../docs/160-deep-researcher-agent-24x7.md) — Deep Researcher Agent (P13 source).
11. [`../../docs/162-paper2agent-reimagining-papers-as-agents.md`](../../docs/162-paper2agent-reimagining-papers-as-agents.md) — Paper2Agent (P12 source).
12. [`../../docs/163-deer-flow-revisited-may-2026.md`](../../docs/163-deer-flow-revisited-may-2026.md) — DeerFlow 2.0 (P14 source).
13. [`../../docs/164-crewai-multi-agent-framework.md`](../../docs/164-crewai-multi-agent-framework.md) — CrewAI (P15 source).
14. [`../../docs/165-ralph-autonomous-loop.md`](../../docs/165-ralph-autonomous-loop.md) — Ralph (P16 source).
15. [`../../docs/106-memento-paper-theory.md`](../../docs/106-memento-paper-theory.md) → [`107`](../../docs/107-memento-cbr-memory.md) → [`108`](../../docs/108-memento-codebase-mcp.md) → [`109`](../../docs/109-memento-results-and-harness.md) — Memento (P17 source).
16. [`../../docs/15-tree-of-thoughts-lats.md`](../../docs/15-tree-of-thoughts-lats.md), [`../../docs/97-qwen-prm.md`](../../docs/97-qwen-prm.md) — ToT/LATS + process-reward modelling (P18 sources).
17. [`../../docs/128-knowledge-graphs-as-substrate.md`](../../docs/128-knowledge-graphs-as-substrate.md), [`../../docs/129-kg-rag-hybrid-retrieval.md`](../../docs/129-kg-rag-hybrid-retrieval.md), [`../../docs/130-distributed-sql-as-agent-memory.md`](../../docs/130-distributed-sql-as-agent-memory.md) — KG substrate (P19 sources).
18. [`../../docs/150-temporal-durable-execution-substrate.md`](../../docs/150-temporal-durable-execution-substrate.md) — Temporal (P20 source).

A senior engineer can absorb this in ~2 weeks; a strong junior in ~4–6.

---

## §9 — One-paragraph summary

> **Polaris** (renamed from Polaris) is the v2 build of the autonomous deep research agent that already ships with Polaris's mature P0–P7 behavioural spine (cross-model adversarial review, bright-line gates, structural provenance, reproducibility ledger, polymath domain shells). Phases P8–P20 add the May-2026 architectural canon's substrate-level upgrades: tiered MEMTIER memory closes the 14pp/72h flat-memory degradation; a Feynman-style Verifier subagent enforces source-grounded outputs structurally; Paper2Agent ingestion turns the literature into MCP-callable tools; Deep Researcher Agent's zero-cost monitoring brings 24/7 daemon operation to $0.08/cycle; DeerFlow 2.0's surface stack adds 6 IM channels, multi-runtime OAuth, and a LangGraph-compatible gateway; Ctx2Skill adversarial self-play constructs context-specific skills without external feedback; HeavySkill parallel-reasoning-with-deliberation becomes the default inner skill, eventually RLVR-internalised into model weights; CrewAI Flows handle compliance-heavy paths; Ralph fresh-context iterations stabilise long coding loops; Memento's M-MDP case bank gives soft-Q retrieval over outcomes; Tree-of-Thoughts/LATS handles the hardest reasoning; a knowledge-graph substrate connects programmes across months; Temporal durable execution makes multi-month programmes crash-safe. Ship the critical path (P8 + P11 + P12 + P13 + P14) in ~6 months for a v2.0 that is, by every measurement we can run today, the most powerful autonomous research agent in the open-source ecosystem.

---

*Plan version: v2-plan-2026-05-07. Author: Polaris (formerly Polaris) — synthesising the harness-engineering canon. Subject to revision under the same bright-line gates as the codebase itself.*
