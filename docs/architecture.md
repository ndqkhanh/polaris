---
title: Polaris — Architecture
description: >-
  The full architecture of Polaris in mermaid: component stack, package graph,
  agent loop, memory, daemon scheduler, bright-line gate decision flow, and
  deployment modes. Every block named in the diagrams maps 1:1 to a page under
  `docs/blocks/`.
---

# Polaris — Architecture

A **domain-pluggable, daemon-first research harness** built around a single
discipline rule: the model that wrote a claim is never the model that judges
it. Polaris runs continuously, owns a research **program** end-to-end (design
→ literature → experiments → writing → submission → rebuttal → release →
impact), and surfaces only on bright-line gates. The runtime is independent
(no dependency on Lyra or ARIS); the patterns are mirrored, the code is
fresh.

Sibling project: [Lyra](../../lyra/docs/architecture.md) — same harness
philosophy, different scope (coding vs. research). Shared design vocabulary:
Permission Bridge, ReasoningBank, HIR observability, four-mode taxonomy.

---

## 1. Goals and measurable targets

| Target | Metric | Baseline / status |
|---|---|---|
| End-to-end research program from one command | `polaris program start` runs idea-triage → lit-survey → experiment → draft → submission gate | Phases 1–7 shipped; 360 tests across 8 packages |
| Cross-model adversarial review never bypassed | 100% of `reviewer: required` skills audited by a different family before claim emission | Architecturally enforced ([block 02](blocks/02-cross-model-adversarial-pair.md)) |
| No claim leaves without provenance | 0 claim rows in any artifact without a matching Provenance Ledger entry + verifier verdict | ClaimGate hook ([block 08](blocks/08-hooks-and-claim-gate.md)) |
| Bright-line actions never auto-execute | 0 publish / spend / contact-human / ground-truth-write / identity-use actions taken without HITL approval | 20 gates in code; `--yolo` cannot bypass ([block 14](blocks/14-bright-line-gates.md)) |
| Domain-pluggable | ML, biomed, math, physics, social, engineering each ship as peer shells with their own citation styles + ethics gates | All six shipped in P6 ([block 11](blocks/11-domain-shell.md)) |
| Daemon survives unattended overnight runs | Backlog drains with bright-line escalations written to `STATUS.md`; no silent retries past a gate | P7 daemon ([block 13](blocks/13-daemon-and-scheduler.md)) |
| Auto-grown skill library | Repeating tool patterns become candidate `SKILL.md` files; promotion gated by held-out eval | P7 auto-creator ([block 10](blocks/10-skill-auto-creator.md)) |
| Reproducibility by construction | Every experiment emits an env+seed+data+code+hardware manifest; absence ⇒ run did not happen | `experiment-lifecycle` skill (P2) |

All targets are exercised in the cross-package integration tests under
`tests/`; the eval harness ([block 20](blocks/20-eval-harness.md))
re-measures them on each phase release.

## 2. Non-goals

1. **Not** a chat companion. Polaris works in artifacts (program plans,
   surveys, experiment plans, papers, rebuttals, release bundles) — not in
   conversation.
2. **Not** a replacement for a human researcher. The autonomy is bounded on
   purpose; bright lines always pause for human judgment.
3. **Not** a coding harness. Coding-shaped tasks belong in
   [Lyra](../../lyra/) — Polaris refuses them and points the user there.
4. **Not** ML-locked. ML is the first domain shell; the runtime is
   domain-agnostic. Cross-domain evidence rules and ethics gates are
   first-class.
5. **Not** a hosted SaaS. The daemon is local-first; collaboration arrives
   via the Research Ops layer ([block 12](blocks/12-research-ops-layer.md)),
   not a control plane.
6. **Not** a fork of ARIS or Lyra. We learn from both; we depend on neither.
   ADR-001 locks this in.

## 3. Architectural commitments

Each commitment is a contract Polaris will not violate, the failure mode it
prevents, and the cost we accept. Detailed trade-offs and rejected
alternatives belong in a future `architecture-tradeoff.md`.

### 3.1. Cross-model adversarial pair (ADR-002)

The executor and reviewer are required to be **different model families**.
The runtime refuses to start if `executor.family == reviewer.family`. Skills
with `reviewer: required` in their frontmatter cannot ship a claim until
the reviewer has audited it.

- Prevents: self-play blind spots — narrative fluency without verification.
- Accepts: ~1.4–1.8× token cost on reviewer-required skills; two API keys.

### 3.2. Program is the unit of memory (ADR-003)

Memory is keyed by **research program**, not by paper or session. A program
holds: a Program Graph (papers, ideas, experiments, claims), a Research
Wiki (cited, TTL-decayed notes), a ReasoningBank (strategies that worked,
anti-patterns that didn't), and a Provenance Ledger (every claim → evidence
+ verifier verdict).

- Prevents: re-doing the same survey across sessions, drift between session
  summaries and the canonical state of the program.
- Accepts: filesystem-first storage discipline (JSONL + markdown, no
  pickles); programs are directories, not opaque DB rows.

### 3.3. Bright-line gates are in code, not config (ADR-004)

A short, named list of irreversible-action classes (publish, spend,
contact-human, ground-truth-write, identity-use) always pauses for human
approval. Twenty gates ship today (`BL-PUBLISH`, `BL-MASS-EMAIL`,
`BL-LARGE-RUN`, `BL-DELETE-PRIMARY`, `BL-PII`, `BL-CAMERA-READY-SHIP`,
`BL-RETRACTION`, `BL-DAEMON-START`, `BL-PROMOTE-SKILL`, `BL-SPEND-OVER`,
…). Users can add stricter overrides via `policy.yaml`; they cannot
remove gates. `--yolo` and `--bypass` do not affect bright lines.

- Prevents: "what if the daemon emails my PI" failure modes.
- Accepts: HITL latency on a small, named set of operations.

### 3.4. Provenance is structural — ClaimGate is a hook, not a prompt

The ClaimGate hook ([block 08](blocks/08-hooks-and-claim-gate.md)) runs on
`PostToolUse(emit_claim)` and refuses to write the claim row unless the
Provenance Ledger has an entry linking it to a piece of evidence and a
verifier verdict. No prompt-side discipline; deterministic code.

- Prevents: prose-only claims, "I think this is true" output reused
  downstream.
- Accepts: every claim emission pays one ledger write + one verifier call.

### 3.5. Filesystem-first persistence

Program Graph, Research Wiki, ReasoningBank, Provenance Ledger, and the
daemon's `TaskQueue` are JSONL or markdown on disk. No databases in the
critical path. Any tool that can `cat`, `grep`, or `jq` can audit Polaris
state.

- Prevents: ungreppable state, vendor lock-in, opaque crash recovery.
- Accepts: scale ceiling at the working-set size that fits a single
  research program (months, not years of full-org history).

### 3.6. Domain shells are peers, not a hierarchy (block 11)

`MLShell`, `BioShell`, `MathShell`, `PhysicsShell`, `SocialShell`,
`EngShell` each declare their own evidence kinds (benchmark, RCT, proof,
simulation, dataset, artefact), citation styles, and ethics gates
(`PHIGate`, `IRBApprovalGate`, `ProofImportClosureGate`,
`SimulationDeterminismGate`, `InformedConsentGate`, `ArtefactSafetyGate`).
The runtime loads the right shell per program; nothing in the kernel
assumes ML.

- Prevents: ML-leaderboard thinking leaking into bio or social science work.
- Accepts: each new domain is a real shell, not a config flag.

### 3.7. Four-mode permission taxonomy

Every session runs under one of `edit_automatically`, `ask_before_edits`,
`plan_mode`, or `auto_mode`. The Permission Bridge
([block 07](blocks/07-permission-bridge-research-edition.md)) is the only
path to side-effects — every tool flows through it. `auto_mode` is a
heuristic router that picks among the other three based on the active
skill and program policy. `pre_approved_kinds` lets HITL escalations
register a one-shot bypass for a specific action class.

- Prevents: LLM-decided authorization, prompt-injected tool misuse.
- Accepts: ~1ms median per tool call; one extra decision per side effect.

### 3.8. Daemon-first scheduling (block 13)

`polaris daemon start` reads the backlog, picks the next viable task
(FIFO, dependency-aware, or reviewer-tier-aware), runs it under the
program's permission posture, and on bright-line escalation pauses,
writes `STATUS.md`, and notifies. The backlog is append-only — reorder =
new entry that supersedes the prior one.

- Prevents: silent retries past a bright-line gate; reorder races.
- Accepts: daemon defaults to `ask_before_edits` posture; programs must
  explicitly elevate.

### 3.9. Self-evolving skill library (block 10)

The skill auto-creator runs as an idle policy in the daemon. It detects
repeating tool patterns in the trace, drafts a candidate `SKILL.md`,
runs a held-out eval, and only promotes under `BL-PROMOTE-SKILL`
(human-approved). Skills are Markdown SKILL.md + optional Python tool
module (ADR-005), interoperable with Lyra and ARIS skill formats.

- Prevents: re-learning the same workflow across programs.
- Accepts: held-out eval cost per candidate; pruning loop every N
  promotions.

### 3.10. HIR-compatible observability (block 16)

Every span emits OTel GenAI semantic attributes plus primitive tags for
the [Gnomon HIR schema](../../gnomon/docs/architecture.md). `AgentLoop.start`
/ `AgentLoop.step` / `AgentLoop.end`, `BrightLine.escalate`,
`ClaimGate.accept|reject`, `ReviewerVote.{accept,reject,needs-work}`,
`SkillExtractor.candidate` are all first-class.

- Prevents: trace format lock-in, reinvention of evaluation infrastructure.
- Accepts: HIR schema stability risk (mirrored upstream; breaking changes
  require migration script).

---

## 4. Component stack

Top-to-bottom: surfaces (CLI, daemon, MCP), runtime (loop + cross-model
pair), discipline (perms + hooks + bright lines), memory, skill engine,
domains, ops, observability.

```mermaid
flowchart TB
    User([User / Advisor])

    subgraph Surfaces["Surfaces (entry points)"]
        CLI["polaris-cli<br/>4-mode REPL<br/>slash commands"]
        Daemon["polaris-daemon<br/>backlog scheduler<br/>idle policies"]
        MCP["polaris-mcp<br/>external tool adapter"]
    end

    subgraph Runtime["Runtime — polaris-core"]
        Loop["Agent loop (01)<br/>build · call · dispatch · review · emit"]
        Pair["Cross-model adversarial pair (02)<br/>executor.family ≠ reviewer.family"]
        CostRouter["Cost router + budget (15)<br/>fast / smart slot routing"]
    end

    subgraph Discipline["Discipline — every side effect goes through here"]
        Perms["Permission bridge (07)<br/>edit_auto · ask · plan · auto"]
        Hooks["Hooks bus + ClaimGate (08)<br/>Pre/PostToolUse · Stop"]
        BL["Bright-line gates (14)<br/>20 named, in-code, unbypassable"]
        Verifier["Verifier cross-channel (19)<br/>trace ↔ artifact ↔ env"]
    end

    subgraph Memory["Memory — filesystem-first, JSONL + Markdown"]
        PG["Program graph (03)<br/>papers · ideas · experiments · claims"]
        Wiki["Research wiki (04)<br/>cited · TTL-decayed notes"]
        RB["ReasoningBank (05)<br/>strategies · anti-patterns"]
        PL["Provenance ledger (06)<br/>claim → evidence → verdict"]
    end

    subgraph Skills["Skills — polaris-skills"]
        Engine["Skill engine (09)<br/>loader · router · refiner"]
        AutoCreator["Skill auto-creator (10)<br/>pattern → candidate → eval → promote"]
    end

    subgraph Domains["Domains — polaris-domains (peers)"]
        ML["MLShell"]
        Bio["BioShell"]
        Math["MathShell"]
        Phys["PhysicsShell"]
        Soc["SocialShell"]
        Eng["EngShell"]
    end

    subgraph Ops["Research ops — polaris-ops"]
        Compute["Compute / budget alerts<br/>BL-SPEND-OVER"]
        IRB["IRB / consent / safety"]
        Collab["Collab + sponsor reports"]
        Subagent["Subagent + worktree (18)"]
    end

    subgraph Obs["Observability + evals"]
        HIR["HIR observability (16)<br/>OTel + Gnomon tags"]
        Evals["Eval harness (20)<br/>polaris-evals"]
    end

    User --> CLI
    User --> Daemon
    CLI --> Loop
    Daemon --> Loop
    MCP --> Loop

    Loop --> Pair
    Loop --> CostRouter
    Loop --> Perms
    Perms --> Hooks
    Hooks --> BL
    Hooks --> Verifier

    Loop --> Engine
    Engine --> AutoCreator
    Engine --> ML
    Engine --> Bio
    Engine --> Math
    Engine --> Phys
    Engine --> Soc
    Engine --> Eng

    Loop --> PG
    Loop --> Wiki
    Loop --> RB
    Hooks --> PL

    Loop --> Compute
    Loop --> IRB
    Loop --> Collab
    Loop --> Subagent

    Loop --> HIR
    HIR --> Evals
    Evals -.measures.-> Pair
    Evals -.measures.-> BL
    Evals -.measures.-> PL

    classDef surface fill:#e3f2fd,stroke:#1976d2
    classDef runtime fill:#fff3e0,stroke:#ef6c00
    classDef discipline fill:#fce4ec,stroke:#c2185b
    classDef memory fill:#e8f5e9,stroke:#2e7d32
    classDef skills fill:#f3e5f5,stroke:#7b1fa2
    classDef domains fill:#fffde7,stroke:#f9a825
    classDef ops fill:#ede7f6,stroke:#5e35b1
    classDef obs fill:#eceff1,stroke:#455a64

    class CLI,Daemon,MCP surface
    class Loop,Pair,CostRouter runtime
    class Perms,Hooks,BL,Verifier discipline
    class PG,Wiki,RB,PL memory
    class Engine,AutoCreator skills
    class ML,Bio,Math,Phys,Soc,Eng domains
    class Compute,IRB,Collab,Subagent ops
    class HIR,Evals obs
```

---

## 5. Package dependency graph

The eight Python packages under `packages/` and how they depend on each
other. `polaris-core` is the only package every other surface depends on;
domains and skills are peers; daemon and CLI are sibling surfaces.

```mermaid
flowchart LR
    Core["polaris-core<br/>loop · memory · perms · hooks · obs"]
    Skills["polaris-skills<br/>built-in skill library"]
    Domains["polaris-domains<br/>ML · bio · math · physics · social · eng"]
    Ops["polaris-ops<br/>compute · IRB · collab · sponsor"]
    Evals["polaris-evals<br/>faithfulness · claim coverage · invariants"]
    MCP["polaris-mcp<br/>external tool adapter"]
    CLI["polaris-cli<br/>4-mode REPL"]
    Daemon["polaris-daemon<br/>backlog scheduler"]

    Skills --> Core
    Domains --> Core
    Ops --> Core
    Evals --> Core
    MCP --> Core

    Skills --> Domains
    Skills --> Ops

    CLI --> Core
    CLI --> Skills
    CLI --> Domains
    CLI --> MCP

    Daemon --> Core
    Daemon --> Skills
    Daemon --> Ops
    Daemon --> Evals

    classDef kernel fill:#fff3e0,stroke:#ef6c00,stroke-width:2px
    classDef lib fill:#f3e5f5,stroke:#7b1fa2
    classDef surface fill:#e3f2fd,stroke:#1976d2

    class Core kernel
    class Skills,Domains,Ops,Evals,MCP lib
    class CLI,Daemon surface
```

---

## 6. Canonical control flow — one agent-loop iteration

This is what runs every time the loop ticks (block 01). Cross-model
adversarial review is non-optional when the active skill declares
`reviewer: required`.

```mermaid
sequenceDiagram
    autonumber
    participant Loop as Agent loop (01)
    participant CG as Context (PG + RB + Wiki)
    participant Exec as Executor model
    participant PB as Permission bridge (07)
    participant BL as Bright-line gates (14)
    participant Tool as Tool / skill
    participant Hooks as Hooks + ClaimGate (08)
    participant PL as Provenance ledger (06)
    participant Rev as Reviewer model<br/>(different family)
    participant HIR as HIR observability (16)

    Loop->>HIR: AgentLoop.start
    Loop->>CG: load(program, recent_turns, active_skill)
    CG-->>Loop: prompt context
    Loop->>Exec: chat.completions(prompt, tools)
    Exec-->>Loop: tool_call(name, args)

    Loop->>PB: authorize(tool_call, mode)
    PB->>BL: bright_line_check(action_class)
    alt bright-line hit
        BL-->>PB: escalate(gate_id)
        PB-->>Loop: paused
        Loop->>HIR: BrightLine.escalate(gate_id, action)
        Note over Loop: write STATUS.md, await HITL
    else allowed
        PB-->>Loop: allow
        Loop->>Tool: execute(args)
        Tool-->>Loop: result
        Loop->>Hooks: PostToolUse(tool, result)
        Hooks->>PL: append_if_claim(claim, evidence_ref)
        Hooks-->>Loop: critique | ok
    end

    opt skill declares reviewer: required
        Loop->>Rev: audit(artifact, rubric)
        Rev-->>Loop: vote(accept | reject | needs-work)
        Loop->>HIR: ReviewerVote
        alt reject / needs-work
            Loop->>Loop: fold critique → next iteration
        end
    end

    Loop->>HIR: AgentLoop.end(cost, tokens, verdict)
```

---

## 7. Memory layer — what gets written, where

Memory is filesystem-first. A program is a directory; every read/write is
greppable. The four memory blocks are independent stores with one
write-only invariant: the Provenance Ledger is append-only.

```mermaid
flowchart LR
    subgraph Inputs["Inputs to memory"]
        Step["Loop step result"]
        Reviewer["Reviewer verdict"]
        Verifier["Verifier verdict"]
    end

    subgraph Stores["Program-scoped stores (JSONL + MD)"]
        PG["Program graph (03)<br/>nodes.jsonl · edges.jsonl<br/>papers · ideas · experiments · claims"]
        Wiki["Research wiki (04)<br/>pages/*.md · index.jsonl<br/>cited · TTL-decayed"]
        RB["ReasoningBank (05)<br/>strategies.jsonl · antipatterns.jsonl"]
        PL["Provenance ledger (06)<br/>ledger.jsonl · APPEND-ONLY"]
    end

    subgraph Consumers["Consumers"]
        Loop["Next loop iteration"]
        Reports["Sponsor / IRB reports"]
        Audit["External audit"]
        Skills["Skill auto-creator"]
    end

    Step --> PG
    Step --> Wiki
    Step --> RB
    Reviewer --> PL
    Verifier --> PL

    PG --> Loop
    Wiki --> Loop
    RB --> Loop
    RB --> Skills

    PL --> Reports
    PL --> Audit
    PG --> Reports

    classDef store fill:#e8f5e9,stroke:#2e7d32
    classDef append fill:#ffebee,stroke:#c62828,stroke-width:2px
    class PG,Wiki,RB store
    class PL append
```

---

## 8. Daemon scheduler loop

`polaris daemon start` runs forever. Backlog drains under the program's
permission posture; bright-line escalations always halt the task and
write a structured ask to `STATUS.md`. Idle policies (sleep / housekeeping
/ self-evolve) keep the daemon productive between user-issued tasks.

```mermaid
stateDiagram-v2
    [*] --> Boot
    Boot --> Idle: BL-DAEMON-START approved

    state Idle {
        [*] --> CheckBacklog
        CheckBacklog --> PickTask: backlog non-empty
        CheckBacklog --> IdlePolicy: backlog empty
        IdlePolicy --> Sleep: policy=sleep
        IdlePolicy --> Housekeeping: policy=housekeeping<br/>(prune wiki, decay TTL)
        IdlePolicy --> SelfEvolve: policy=self-evolve<br/>(skill auto-creator)
        Sleep --> CheckBacklog
        Housekeeping --> CheckBacklog
        SelfEvolve --> CheckBacklog
    }

    Idle --> Running: PickTask

    state Running {
        [*] --> Loop
        Loop --> Loop: step ok
        Loop --> Verify: end_turn
        Verify --> Commit: verifier accept
        Verify --> Loop: needs-work
    }

    Running --> Idle: Commit (backlog updated)
    Running --> Paused: BrightLine.escalate
    Paused --> Idle: HITL approves<br/>(pre_approved_kinds)
    Paused --> Cancelled: HITL rejects
    Cancelled --> Idle

    Idle --> [*]: polaris daemon stop
```

---

## 9. Bright-line gate decision

Every side effect goes through this decision. The gate list is in code,
not config — users can add overrides but cannot remove gates. `--yolo` and
`--bypass` short-circuit *non*-bright-line ask prompts, never bright lines.

```mermaid
flowchart TD
    Tool[Tool call from agent loop]
    Classify{Classify action class}
    BL{Bright-line<br/>action class?}
    PreAppr{In `pre_approved_kinds`<br/>for this session?}
    Mode{Permission mode}
    HITL[Pause · write STATUS.md · notify · await human]
    Allow[Execute tool]
    Ask[Ask user inline]
    Deny[Reject + critique]

    Tool --> Classify
    Classify --> BL
    BL -->|yes| PreAppr
    PreAppr -->|yes| Allow
    PreAppr -->|no| HITL
    HITL -->|approve| Allow
    HITL -->|reject| Deny

    BL -->|no| Mode
    Mode -->|edit_automatically| Allow
    Mode -->|ask_before_edits| Ask
    Mode -->|plan_mode| Deny
    Mode -->|auto_mode| Heuristic{Heuristic<br/>by skill + risk}
    Heuristic -->|low risk| Allow
    Heuristic -->|medium| Ask
    Heuristic -->|high| HITL

    Ask -->|yes| Allow
    Ask -->|no| Deny

    classDef brightline fill:#ffebee,stroke:#c62828,stroke-width:2px
    classDef allow fill:#e8f5e9,stroke:#2e7d32
    classDef deny fill:#fff3e0,stroke:#ef6c00
    class BL,HITL brightline
    class Allow allow
    class Deny deny
```

---

## 10. Cross-model adversarial pair (the rule that defines Polaris)

The runtime refuses to start if executor and reviewer share a model
family. ADR-002 locks this in; the cost router ([block 15](blocks/15-cost-router-and-budget.md))
must always return two slots from different families.

```mermaid
flowchart LR
    Skill["Active skill<br/>(reviewer: required)"]
    Router["Cost router (15)<br/>fast / smart slot"]

    subgraph FamilyA["Family A (e.g. Anthropic)"]
        Exec["Executor<br/>writes claim"]
    end

    subgraph FamilyB["Family B (e.g. OpenAI / Google / DeepSeek)"]
        Rev["Reviewer<br/>audits claim"]
    end

    Artifact[Draft artifact + claim]
    PL["Provenance ledger (06)"]

    Skill --> Router
    Router -->|family=A| Exec
    Router -->|family=B<br/>family≠A enforced| Rev

    Exec --> Artifact
    Artifact --> Rev
    Rev -->|accept| PL
    Rev -->|reject / needs-work| Exec

    Note[/"Invariant: assert exec.family ≠ rev.family<br/>at session start. Refuse to boot otherwise."/]

    classDef rule fill:#ffebee,stroke:#c62828,stroke-width:2px
    class Note rule
```

---

## 11. Domain shells — peers, not a hierarchy

Each shell owns its evidence kinds, citation styles, and ethics gates.
The runtime kernel is domain-agnostic; loading a program loads its shell.

```mermaid
flowchart TB
    Kernel["polaris-core kernel<br/>(no domain assumptions)"]

    subgraph Shells["polaris-domains — peer shells"]
        ML["MLShell<br/>evidence: benchmark · ablation<br/>citation: ICML/NeurIPS<br/>gates: dataset-license · model-card"]
        Bio["BioShell<br/>evidence: RCT · in-vivo · in-vitro<br/>citation: Vancouver / NLM<br/>gates: PHIGate · IRBApprovalGate"]
        Math["MathShell<br/>evidence: proof · theorem<br/>citation: AMS / arXiv<br/>gates: ProofImportClosureGate"]
        Phys["PhysicsShell<br/>evidence: simulation · experiment<br/>citation: APS / arXiv<br/>gates: SimulationDeterminismGate"]
        Soc["SocialShell<br/>evidence: survey · interview · IRB<br/>citation: APA / Chicago<br/>gates: InformedConsentGate · PHIGate"]
        Eng["EngShell<br/>evidence: artefact · field-test<br/>citation: IEEE / ACM<br/>gates: ArtefactSafetyGate"]
    end

    Program["Program (selects one shell at init)"]

    Program --> Kernel
    Program -->|loads| ML
    Program -->|or| Bio
    Program -->|or| Math
    Program -->|or| Phys
    Program -->|or| Soc
    Program -->|or| Eng

    ML --> Kernel
    Bio --> Kernel
    Math --> Kernel
    Phys --> Kernel
    Soc --> Kernel
    Eng --> Kernel

    classDef kernel fill:#fff3e0,stroke:#ef6c00,stroke-width:2px
    classDef shell fill:#fffde7,stroke:#f9a825
    class Kernel kernel
    class ML,Bio,Math,Phys,Soc,Eng shell
```

---

## 12. Deployment modes

1. **Local interactive.** `polaris` REPL on a researcher's laptop. Default
   mode `ask_before_edits`. No daemon. Single program.
2. **Local daemon.** `polaris daemon start`. Backlog drains under the
   program's permission posture. Bright-line escalations notify via the
   user's configured channel (file, email, Slack, etc.). HITL approves
   inline by editing `STATUS.md`.
3. **Local + cloud experiment runners.** Long experiments burst to rented
   compute via `polaris-ops` adapters. The recipe-hash + reproducibility
   manifest travels with the run; results land back as a PG node with
   provenance row.
4. **Multi-program advisor mode (v2).** A senior researcher runs Polaris
   across several PhD-student programs simultaneously, with per-program
   policy and shared ReasoningBank. Out of scope for v1.

---

## 13. Security posture (summary)

- Permission Bridge is the **only** path to side effects — no "direct"
  tool call exists.
- Bright-line gates are **in code** (not config) and are checked before
  the permission mode decision; `--yolo` and `--bypass` cannot reach them.
- ClaimGate refuses to write a claim row without a Provenance Ledger
  entry — prose-only output cannot be reused downstream.
- Cross-model adversarial review is enforced at session boot — same-family
  pairs fail to start.
- Domain ethics gates (`PHIGate`, `IRBApprovalGate`,
  `InformedConsentGate`, `ArtefactSafetyGate`, …) are loaded by the
  domain shell and run before any human-subjects, PII, or artefact-
  release action.
- Reproducibility manifest is a side effect of every experiment run —
  absence is treated as the run not having happened.
- Daemon notifications use OS-level channels first; hosted webhooks
  require explicit opt-in per program.

---

## 14. Extensibility surfaces

Four user-facing extensibility points (compatible with Lyra and Claude
Code skill formats per ADR-005):

1. **Skills** — `SKILL.md` + optional Python tool module under
   `polaris-skills/` or any plugin path. Promotion to the shipped library
   gated by `BL-PROMOTE-SKILL`.
2. **Domain shells** — a new shell is a new package implementing the
   shell protocol (evidence kinds, citation style, ethics gates). It is
   a peer, not a configuration.
3. **MCP servers** — external tool integration via `polaris-mcp`.
   Registered in `policy.yaml` or `polaris mcp add`.
4. **Hooks** — deterministic guardrails on lifecycle events
   (`PreToolUse`, `PostToolUse`, `Stop`, `BrightLine.escalate`).
   ClaimGate is the canonical example; users add domain-specific hooks
   (PII scanner, license checker, energy-budget meter).

---

## 15. What we are explicitly not committing to (yet)

- **Own model training.** Polaris is API-first. If self-play-free RL on
  research tasks becomes turnkey, we revisit in v2.
- **Hosted SaaS / multi-tenant.** Programs are local directories. Team
  collaboration arrives via Research Ops adapters, not a control plane.
- **Coding-shaped tasks.** Polaris refuses them and points the user at
  Lyra; the runtimes are siblings, not overlapping.
- **Skill marketplace.** Community distribution via Git repos + a
  promotion gate, not a hosted registry.
- **Cross-program memory sharing by default.** ReasoningBank can be
  shared opt-in; the Program Graph and Provenance Ledger are
  program-scoped on purpose.

---

## 16. References

- [`docs/index.md`](index.md) — landing page with the top-level mermaid.
- [`docs/concepts/adrs/`](concepts/adrs/index.md) — five foundational
  decisions (independent runtime, cross-model pair, program graph,
  bright-line gates, skill format).
- [`docs/blocks/`](blocks/index.md) — twenty per-component specs, each
  named in the diagrams above.
- [`docs/research/roadmap.md`](research/roadmap.md) — phase plan
  (P0 → P7+).
- [`SOUL.md`](../SOUL.md) — what Polaris is for, in language Polaris
  itself reads at session start.
- [`CHANGELOG.md`](../CHANGELOG.md) — what shipped, in order.
- Sibling: [Lyra architecture](../../lyra/docs/architecture.md) — same
  philosophy, coding scope.
- Schema: [Gnomon HIR](../../gnomon/docs/architecture.md) — the
  observability target.
