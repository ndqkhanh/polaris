# POLARIS — v2.4 Deep-Research Roadmap (Tier-2: Training Surface)

> **Living-knowledge supplement to `POLARIS_V2_PLAN.md`,
> `POLARIS_V2_1_SOURCE_FEDERATION_PLAN.md`,
> `POLARIS_V2_2_DEEP_RESEARCH_PLAN.md`, and
> `POLARIS_V2_3_DEEP_RESEARCH_PLAN.md`.** Adds phases **P37–P41**
> covering the *training surface* of the May-2026 deep-research wave:
> Tongyi IterResearch "Heavy" mode, smolagents CodeAgent dispatch,
> Search-R1 / GRPO RL recipe scaffold, AgentPRM / HiPRAG process-reward
> rubrics, and the Biomni datalake + Know-How Library template.
>
> Read alongside [`docs/172`](../../docs/172-polaris-2026-deep-research-roadmap.md)
> (the synthesis), and after the v2.2 / v2.3 plans (prerequisites for
> v2.4 — particularly the three-gate AND, the Tournament + Elo, and
> the WikiGraph backbone).

---

## §0 — Why this supplement

v2.2 closed the gate surface; v2.3 closed the architecture surface.
v2.4 closes the *training* surface — the single biggest unrealised
lever per [docs/172](../../docs/172-polaris-2026-deep-research-roadmap.md)
§3 Gap 1: **Polaris's executor is prompted, not RL-trained.** Tongyi
DeepResearch holds SOTA on HLE / BrowseComp / FRAMES because the
executor is *trained* with rule-based outcome rewards over GRPO.
Polaris's distinctive disciplines (cross-family review, trust tiers,
structural provenance) become *training signals* in this regime —
every BL-* gate becomes a reward shaping rule.

v2.4 ships the *scaffold* — interfaces, reward schemas, retrieved-
token mask spec, process-reward rubrics, test-time scaling, sandbox
abstraction. Actual fine-tuning runs are operator-driven and outside
the scope of this plan; what v2.4 ships is the *contract* between
Polaris's reward functions and any GRPO trainer (veRL, TRL, OpenRLHF).

### Position in the May-2026 landscape

| What others ship | What Polaris v2.4 must match |
|---|---|
| Tongyi DeepResearch → IterResearch "Heavy" parallel rollouts + selection | Test-time-scaling executor with N-rollout dispatch and selection function over Polaris's gate verdicts |
| smolagents CodeAgent → code-as-tool-call (~30% fewer steps) + sandbox abstraction | CodeAgent dispatch primitive with E2B / WASM / Docker sandbox shape |
| Search-R1 / GRPO → RL with retrieved-token masking + outcome reward | Trainer-agnostic reward function + token-mask spec; trust-tier penalty as reward shaping |
| AgentPRM / HiPRAG → process reward for tool-use intermediate quality | Process-reward rubrics usable as `BL-PROMOTE-SKILL` eval-gate criteria even without retraining |
| snap-stanford/Biomni → datalake + Know-How protocol library + domain finetune | Domain-shell template covering all three layers for biomed / ML / math shells |

### Identity — what does NOT change

The fourteen v1 / v2 / v2.1 / v2.2 / v2.3 invariants carry forward
verbatim. v2.4 adds two more, scoped to training:

15. **Reward shaping respects bright lines.** Every `BL-*` code is a
    reward signal: passing the gate adds a positive shaped reward;
    tripping it adds a negative shaped penalty. RL training cannot
    learn to bypass a gate by routing around it.
16. **Training inputs are eval-isolated.** Tasks used as training
    signal cannot also enter a research program graph
    (mirrors `BL-EVAL-LEAK` for the eval surface; this is the analogue
    `BL-TRAIN-LEAK` for the training surface).

---

## §1 — Architecture

```mermaid
flowchart TB
    Loop["Agent loop (block 01)"]

    subgraph Heavy["IterResearch Heavy mode (P37)"]
        Disp["Rollout dispatcher<br/>(N parallel)"]
        Sel["Selection fn<br/>(Elo + gate verdicts)"]
    end

    subgraph Code["CodeAgent dispatch (P38)"]
        Sandbox["Sandbox abstraction<br/>(E2B / WASM / Docker / local)"]
        CodeCall["code-as-tool-call dispatch"]
    end

    subgraph RL["Search-R1 RL recipe scaffold (P39)"]
        Reward["Reward fn<br/>(rule-based outcome + tier-shaping)"]
        Mask["Retrieved-token mask spec"]
        Trainer["Trainer-agnostic interface<br/>(veRL / TRL / OpenRLHF)"]
    end

    subgraph PR["Process-reward rubrics (P40)"]
        PRMgmt["promise-and-progress<br/>+ hierarchical retrieval rewards"]
        PRGate["BL-PROMOTE-SKILL eval-gate criterion"]
    end

    subgraph Bio["Biomni domain template (P41)"]
        Lake["Datalake registry"]
        KH["Know-How Library<br/>(curated protocols)"]
        Tune["Domain-finetune slot"]
    end

    Loop --> Disp
    Disp --> Sel --> Loop
    Loop --> CodeCall --> Sandbox --> Loop
    Loop --> Reward
    Reward --> Mask
    Mask --> Trainer
    Loop --> PRMgmt
    PRMgmt --> PRGate
    Loop -.optional.-> Lake
    Lake --> KH --> Tune

    classDef new fill:#ffe0b2,stroke:#e65100,stroke-width:2px
    class Heavy,Code,RL,PR,Bio new
    class Loop existing
```

### Package map (deltas vs v2.3)

| Package | Status |
|---|---|
| `polaris-core/loop` | **Extended (P37)** — `heavy_mode.py` parallel rollout dispatcher |
| `polaris-skills/codeagent` | **NEW (P38)** — code-as-tool-call dispatch |
| `polaris-research` | **NEW (P39)** — RL recipe scaffold (separate top-level package; no other module depends on it) |
| `polaris-skills/auto_creator` | **Extended (P40)** — `process_reward.py` |
| `polaris-domains/biomed` | **Extended (P41)** — datalake + Know-How registry |

---

## §2 — Phases P37 through P41

### P37 — IterResearch "Heavy" mode

**Why now.** Tongyi DeepResearch's two paradigms include vanilla
ReAct *and* IterResearch "Heavy" mode for test-time scaling — parallel
rollouts followed by a selection function. Polaris's loop is single-
threaded; lifting Heavy mode is the cheapest path to test-time-
scaling SOTA without retraining.

**Source artefacts.** [Alibaba-NLP/DeepResearch](https://github.com/Alibaba-NLP/DeepResearch);
WebSailor V2 (arXiv 2509.13305).

**Concrete deliverables.**

```text
packages/polaris-core/src/polaris_core/loop/
  heavy_mode.py            # NEW — HeavyModeDispatcher
                           # rolls out N candidate trajectories;
                           # selection_fn picks the winner using
                           # Polaris's existing Elo + gate verdicts.
```

**Bright-line gates added.**

```
BL-HEAVY-MODE-COST    Heavy-mode parallel rollouts respect the program's
                      cost envelope; the dispatcher refuses to launch a
                      rollout that would push spend past BL-SPEND-OVER.
```

**Effort.** ~1.5 weeks.

---

### P38 — smolagents CodeAgent dispatch

**Why now.** smolagents' CodeAgent emits *Python code* as the tool-call
surface (~30% fewer steps than JSON tool-calls; HF's
`open_deep_research` example hit 55% on GAIA). The sandbox abstraction
(E2B / Modal / Docker / WebAssembly) is also where Polaris is weakest
(local execution today). Adopting both gives Polaris a sharper
execution primitive for one domain shell at a time.

**Source artefacts.** [huggingface/smolagents](https://github.com/huggingface/smolagents).

**Concrete deliverables.**

```text
packages/polaris-skills/src/polaris_skills/codeagent/
  __init__.py
  dispatch.py              # NEW — CodeAgentDispatcher
  sandbox.py               # NEW — Sandbox protocol; LocalSandbox stub
                           # for tests; production wires E2B / WASM.
```

**Bright-line gates added.**

```
BL-CODEAGENT-NETWORK   CodeAgent code execution refuses outbound
                       network calls outside an explicit allowlist.
BL-CODEAGENT-FS        File-system writes inside the sandbox cannot
                       escape the sandbox root.
```

**Effort.** ~1.5 weeks.

---

### P39 — Search-R1 / GRPO RL recipe scaffold

**Why now.** This is **the** lever — the difference between "best
harness" and "best system." Polaris ships the *scaffold* (reward fn,
token-mask spec, trainer-agnostic interface); the actual fine-tuning
run is operator work outside the codebase. The scaffold is what
unlocks the work — without it, the operator has to invent the
contract every time.

**Source artefacts.** [Search-R1 (arXiv 2503.09516)](https://arxiv.org/abs/2503.09516);
[veRL](https://github.com/volcengine/verl); Tongyi DeepResearch GRPO
recipe.

**Concrete deliverables.**

```text
packages/polaris-research/                        # NEW package
  pyproject.toml
  src/polaris_research/
    __init__.py
    rl/
      __init__.py
      reward.py            # PolarisReward — rule-based outcome reward
                           # + tier-shaping penalty (T3-grounded when
                           # T1/T2 reachable = penalty).
      mask.py              # RetrievedTokenMask spec; veRL-compatible.
      trainer_interface.py # Protocol every trainer must satisfy.
```

**Bright-line gates added.**

```
BL-TRAIN-LEAK         Training tasks cannot also enter a research
                      program graph (mirror of BL-EVAL-LEAK for the
                      training surface).
BL-REWARD-BYPASS      A reward function that returns positive reward
                      on a BL-* trip is a bug; the reward harness
                      asserts non-positive reward when bright_line
                      != None.
```

**Effort.** ~3 weeks (scaffold only; training is operator work).

---

### P40 — AgentPRM / HiPRAG process-reward rubrics

**Why now.** Process-reward models (PRMs) reward *intermediate*
quality, not just final outcomes. Even without retraining, the rubrics
themselves are usable as `BL-PROMOTE-SKILL` eval-gate criteria —
auto_creator can reject candidates that don't move a hierarchical-PRM
score.

**Source artefacts.** [AgentPRM (arXiv 2511.08325)](https://arxiv.org/abs/2511.08325);
[HiPRAG (arXiv 2510.07794)](https://arxiv.org/abs/2510.07794);
[GRPO is Secretly a PRM (arXiv 2509.21154)](https://arxiv.org/abs/2509.21154).

**Concrete deliverables.**

```text
packages/polaris-skills/src/polaris_skills/auto_creator/
  process_reward.py         # NEW — PromiseAndProgressRubric +
                            # HierarchicalRetrievalRubric;
                            # used by BL-PROMOTE-SKILL eval-gate.
```

**Bright-line gates added.** None new (extends existing
`BL-PROMOTE-SKILL`).

**Effort.** ~1 week.

---

### P41 — Biomni datalake + Know-How Library template

**Why now.** Biomni (snap-stanford) ships a (datalake + Know-How
Library + domain-finetuned model) triad as the template for a domain
shell. Polaris's biomed shell is the natural target; the same template
can be replicated for ML / math / physics shells in v2.5+.

**Source artefacts.** [snap-stanford/Biomni](https://github.com/snap-stanford/Biomni).

**Concrete deliverables.**

```text
packages/polaris-domains/src/polaris_domains/biomed/
  datalake.py               # NEW — DatalakeRegistry; per-source paths
  know_how.py               # NEW — KnowHowLibrary; curated protocol
                            # entries with version + tier metadata.
```

**Bright-line gates added.**

```
BL-DATALAKE-PHI      Datalake entries must pass the existing PHI
                     gate before retrieval. Refresh of the datalake
                     re-runs the gate.
```

**Effort.** ~1.5 weeks.

---

## §3 — Cross-cutting invariants (added by v2.4)

15. **Reward shaping respects bright lines.** Every BL-* gate maps to
    a positive (passes) or negative (trips) shaped reward; RL cannot
    learn to bypass a gate.
16. **Training inputs are eval-isolated.** Mirror of BL-EVAL-LEAK for
    the training surface.

---

## §4 — Sequencing

| Wave | Phases | Effort |
|---|---|---|
| **W0** | P37 IterResearch Heavy mode | ~1.5 weeks |
| **W0** | P38 CodeAgent dispatch | ~1.5 weeks |
| **W0** | P40 Process-reward rubrics | ~1 week |
| **W1** | P39 Search-R1 / GRPO scaffold | ~3 weeks |
| **W1** | P41 Biomni datalake template | ~1.5 weeks |

Total: **~8.5 weeks** for the v2.4 surface.

---

## §5 — Success criteria for v2.4 as a whole

- ✅ Heavy-mode dispatcher rolls out N candidates and the selection
  function picks one via Elo + gate verdicts.
- ✅ CodeAgent dispatch executes code in a sandbox with allowlist-
  network and FS-jail enforcement.
- ✅ RL reward function asserts non-positive reward on BL-* trips
  (BL-REWARD-BYPASS guard).
- ✅ Process-reward rubrics score a planted candidate-skill set with
  monotonic discrimination.
- ✅ Biomed datalake + Know-How Library round-trips on a fixture.
- ✅ All v2.3 polaris tests still pass; v2.4 introduces no
  regressions.
