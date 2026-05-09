---
title: Polaris — System Design
description: >-
  The on-disk layout, data model, CLI / daemon surfaces, schemas, deployment
  topology, SLOs, failure handling, and security boundaries that make the
  Polaris runtime concrete.
---

# Polaris — System Design

This page is the concrete counterpart to [`architecture.md`](architecture.md).
Where the architecture page names *what exists* and *why*, this page names
*the file paths, the schemas, the CLI commands, the events, the failure
modes, and the SLOs* that an integrator or operator needs to actually run
Polaris.

## 1. Topology

Polaris is **local-first**. A Polaris install is a per-user process tree on
a researcher's laptop or workstation: the REPL (`polaris`), the daemon
(`polaris daemon`), and any external MCP servers the user has registered.
There is no central server in v1.

```mermaid
flowchart LR
    User([User])
    REPL["polaris<br/>(REPL)"]
    Daemon["polaris-daemon<br/>(long-running)"]
    Core["polaris-core<br/>shared runtime<br/>(both surfaces)"]

    subgraph Disk["~/.polaris/programs/&lt;program&gt;/"]
        PG[Program graph]
        Wiki[Research wiki]
        RB[ReasoningBank]
        PL[Provenance ledger]
        Backlog[backlog.jsonl]
        Status[STATUS.md]
        Trace["hir/trace.jsonl"]
    end

    subgraph Models["Model providers (HTTPS)"]
        FamilyA["Family A<br/>(executor)"]
        FamilyB["Family B<br/>(reviewer)"]
    end

    subgraph MCP["MCP servers (stdio / HTTP)"]
        Web[Web fetch]
        Arxiv[arXiv]
        KB[Enterprise KB]
    end

    subgraph Cloud["Optional cloud (opt-in)"]
        Runner[Experiment runner]
    end

    User --> REPL
    User --> Daemon
    REPL --> Core
    Daemon --> Core
    Core <--> Disk
    Core --> FamilyA
    Core --> FamilyB
    Core --> Web
    Core --> Arxiv
    Core --> KB
    Core -.opt-in.-> Runner
```

Everything except the model and MCP HTTPS calls is on local disk.

## 2. On-disk layout

A Polaris install owns three roots:

```
~/.polaris/                          per-user state
  config.yaml                        global defaults (model slots, channels)
  policy.yaml                        user overrides for permission rules
  programs/                          one directory per program
    <program-id>/
      program.yaml                   id, title, domain, posture, owner
      graph/
        nodes.jsonl                  papers · ideas · experiments · claims
        edges.jsonl                  typed edges (cites, supports, refutes)
      wiki/
        index.jsonl                  page index with TTL
        pages/<slug>.md              cited markdown notes
      reasoning/
        strategies.jsonl             positive lessons
        antipatterns.jsonl           negative lessons
      provenance/
        ledger.jsonl                 APPEND-ONLY · claim → evidence → verdict
      ops/
        backlog.jsonl                APPEND-ONLY · task queue
        STATUS.md                    daemon status + HITL escalations
        budget.jsonl                 spend log
      hir/
        trace.jsonl                  observability events
      artefacts/
        <date>/<artefact>            generated outputs (MD, PDF, code)

projects/polaris/                    source tree
  packages/{polaris-core,…}          eight Python packages
  skills/                            top-level Markdown SKILL.md library
  templates/                         NARRATIVE.md, PROGRAM_PLAN.md, …
  wiki/                              schema + seed for the program graph
  docs/                              MkDocs Material site source

$XDG_RUNTIME_DIR/polaris/            ephemeral (sockets, locks)
  daemon.sock                        REPL ↔ daemon control channel
  daemon.pid                         pidfile
```

Programs are directories. The Program Graph, Wiki, ReasoningBank,
Provenance Ledger, and TaskQueue are all JSONL or Markdown — `cat`,
`grep`, `jq`, and `git` are first-class audit tools.

## 3. Data model (canonical schemas)

Python-shaped schemas; the on-disk JSONL is the canonical form. Types are
illustrative — the real definitions live in `polaris_core.models`.

### 3.1 Program

```python
class Program:
    id: str                          # slugged, stable
    title: str
    domain: Literal["ml", "bio", "math", "physics", "social", "eng"]
    posture: PermissionMode          # default: ask_before_edits
    owner: str                       # user identity
    sponsors: list[Sponsor]
    budget: BudgetEnvelope
    created_at: datetime
    archived: bool = False
```

### 3.2 Program Graph

```python
class GraphNode:
    id: ULID
    kind: Literal["paper", "idea", "experiment", "claim", "artefact"]
    title: str
    body: str                        # markdown
    metadata: dict                   # domain-specific (DOI, run-id, …)
    created_at: datetime

class GraphEdge:
    src: ULID
    dst: ULID
    kind: Literal[
        "cites", "supports", "refutes", "derives-from",
        "ablates", "replicates", "supersedes",
    ]
    weight: float                    # 0..1 confidence
    created_at: datetime
```

### 3.3 Provenance Ledger (append-only)

```python
class ProvenanceRow:
    claim_id: ULID                   # references a GraphNode of kind=claim
    evidence_refs: list[EvidenceRef] # non-empty
    reviewer_verdict: Literal["accept", "reject", "needs-work"]
    reviewer_family: str             # MUST differ from executor.family
    verifier_verdicts: list[VerifierVerdict]   # cross-channel
    skill_id: str
    session_id: ULID
    written_at: datetime
```

The ClaimGate hook ([block 08](blocks/08-hooks-and-claim-gate.md))
refuses to register a claim node without a matching ProvenanceRow.

### 3.4 Skill

```python
class Skill:
    id: str                          # slugged
    description: str
    domain: Literal["any", "ml", "bio", "math", "physics", "social", "eng"]
    inputs: list[SkillInput]
    outputs: list[str]               # artefact globs
    triggers: list[str]              # natural-language hints
    permission: PermissionMode       # default mode this skill expects
    reviewer: Literal["required", "optional", "skipped"]
    body: str                        # SKILL.md body
    tool_module: str | None          # optional Python module path
```

### 3.5 Backlog (append-only)

```python
class BacklogEntry:
    id: ULID
    program_id: str
    skill_id: str
    args: dict
    depends_on: list[ULID]
    priority: int
    created_at: datetime
    superseded_by: ULID | None       # reorder = new entry, never edit
    state: Literal["queued", "running", "paused", "done", "cancelled"]
```

Reorder = new entry that supersedes the prior one. The daemon never
edits an existing row.

### 3.6 HIR event

```python
class HIREvent:
    ts: int                          # monotonic ns
    kind: HIRKind                    # see §6
    session_id: ULID
    program_id: str
    payload: dict                    # secrets-redacted
    cost_usd: float | None
    tokens_in: int | None
    tokens_out: int | None
```

## 4. CLI surface

### 4.1 Top-level

```
polaris                              start REPL (interactive, default mode = ask_before_edits)
polaris program init <title>         create a new program (writes program.yaml + skeleton)
polaris program list
polaris program archive <id>         archive (BL-RETRACTION applies if claims published)
polaris run <skill> [--args ...]     one-shot skill invocation
polaris daemon start                 BL-DAEMON-START → HITL approval at boot
polaris daemon stop
polaris daemon status                tail STATUS.md
polaris mcp add <name> <transport> <url|cmd>
polaris mcp list
polaris skills list
polaris skills install <git-url>     candidate; needs BL-PROMOTE-SKILL to enter library
polaris evals run [--phase <id>]
polaris --version
```

### 4.2 REPL slash-commands (Phase 1e formalised list)

```
/mode <edit_automatically | ask_before_edits | plan_mode | auto_mode>
/skill <skill-id> [--args ...]
/graph                               render the current Program Graph
/wiki <query>
/budget                              show spend vs envelope
/escalate                            force a bright-line escalation (debug)
/review                              run the eval harness on the active program
/handoff <recipient>                 write a HandoffPackage (BL-HANDOFF)
/quit
```

### 4.3 Permission posture and `pre_approved_kinds`

```yaml
# ~/.polaris/policy.yaml
default_mode: ask_before_edits

programs:
  thesis-2026:
    mode: edit_automatically
    pre_approved_kinds:
      # one-shot HITL bypass for a specific action class
      - kind: BL-LARGE-RUN
        max_uses: 5
        expires_at: "2026-06-01T00:00:00Z"
```

Bright-line gates can never be globally disabled. `pre_approved_kinds`
is the only escape valve and is bounded by `max_uses` and
`expires_at`.

## 5. Daemon protocol

### 5.1 Boot

```
$ polaris daemon start
[BL-DAEMON-START] About to start the daemon for programs:
  - thesis-2026 (mode: ask_before_edits, sponsors: nsf-1234567)
  - cv-replication (mode: plan_mode, sponsors: none)
Approve? [y/N]
```

### 5.2 STATUS.md schema

The daemon writes `~/.polaris/programs/<id>/ops/STATUS.md` whenever it
pauses. The schema is human-readable so HITL can edit it inline:

```markdown
# Polaris daemon — STATUS

- **Program**: thesis-2026
- **Time**: 2026-05-07T03:14:00Z
- **State**: paused
- **Reason**: BL-LARGE-RUN
- **Skill**: experiment-lifecycle
- **Action**: `cluster.submit({nodes: 8, hours: 12, est_cost_usd: 240})`
- **Last 5 trace events**: see hir/trace.jsonl#L1284-L1289

## Approve, reject, or rewrite

To approve: append a line `APPROVED <signature>`.
To reject: append `REJECTED <reason>`.
To rewrite the action: edit the YAML below, then append `REWRITTEN`.

```yaml
nodes: 8
hours: 12
est_cost_usd: 240
```
```

The daemon polls STATUS.md for the trailing token (`APPROVED` /
`REJECTED` / `REWRITTEN`) and resumes accordingly.

### 5.3 Idle policies

When the backlog is empty, the daemon picks an idle policy from
`config.yaml`:

| Policy | Action |
|---|---|
| `sleep` | wait `idle_poll_s` seconds, re-check backlog |
| `housekeeping` | prune Wiki TTL-expired pages, rotate trace, compact ledger index |
| `self-evolve` | run skill auto-creator pass; promote candidates under `BL-PROMOTE-SKILL` |

## 6. HIR event taxonomy

Stable kinds (Phase 1a). Every event carries the fields in §3.6.

| Kind | When |
|---|---|
| `AgentLoop.start` | loop iteration begins |
| `AgentLoop.step` | tool call dispatched |
| `AgentLoop.end` | loop iteration ends; carries cost + verdict |
| `BrightLine.escalate` | gate hit; carries gate_id + action signature |
| `ClaimGate.accept` | claim row written |
| `ClaimGate.reject` | claim emission blocked (missing evidence) |
| `ReviewerVote.accept` | reviewer accepted artifact |
| `ReviewerVote.reject` | reviewer rejected (with critique) |
| `ReviewerVote.needs-work` | reviewer requested revision |
| `Verifier.cross-channel.ok` | trace ↔ artefact ↔ env agree |
| `Verifier.cross-channel.fail` | mismatch detected |
| `SkillExtractor.candidate` | auto-creator drafted a candidate |
| `SkillExtractor.promoted` | `BL-PROMOTE-SKILL` approved |
| `Budget.alert` | `BL-SPEND-OVER` near threshold |
| `Daemon.idle` | idle policy fired |

Compatible with the [Gnomon HIR schema](../../gnomon/docs/architecture.md);
any HAFC / SHP / autogenesis tool that consumes Gnomon traces consumes
Polaris traces unchanged.

## 7. Skill frontmatter v1 (Phase 1d)

The full Phase-1d frontmatter contract:

```yaml
---
id: research-lit                     # slug; matches directory name
description: |
  Multi-source literature survey with novelty grading and wiki ingestion.
domain: any                          # any | ml | bio | math | physics | social | eng
inputs:
  - name: topic
    type: string
    required: true
  - name: max_papers
    type: int
    default: 50
outputs:
  - LIT_SURVEY.md
  - graph/nodes.jsonl#paper          # node-kind appended
  - graph/edges.jsonl#cites
triggers:
  - "literature survey"
  - "lit review"
permission: ask_before_edits         # mode this skill expects
reviewer: required                   # required | optional | skipped
bright_lines: [BL-MASS-EMAIL]        # gates this skill MAY hit
budget:
  max_tokens: 200_000
  max_usd: 1.50
  max_wall_clock_s: 600
---
```

The Skill Engine refuses to load a skill whose frontmatter does not
type-check.

## 8. Bright-line gate registry

The full set is in code (`polaris_core.gates.REGISTRY`) and not user-
extendable. The shape of one entry:

```python
class BrightLineGate:
    id: str                          # e.g. "BL-PUBLISH"
    description: str
    action_classes: list[str]        # action names this gate catches
    notify_channels: list[str]       # default channels for HITL
    pre_approval_allowed: bool       # whether pre_approved_kinds may register
    severity: Literal["block", "warn-and-block"]
```

The 20 v1 gates (selected): `BL-PUBLISH`, `BL-MASS-EMAIL`, `BL-LARGE-RUN`,
`BL-DELETE-PRIMARY`, `BL-PII`, `BL-CAMERA-READY-SHIP`, `BL-RETRACTION`,
`BL-DAEMON-START`, `BL-PROMOTE-SKILL`, `BL-SPEND-OVER`, `BL-HANDOFF`,
`BL-IRB-WAIVER`, `BL-PHI-WRITE`, `BL-IDENTITY-USE`, `BL-OUT-OF-SCOPE`.

## 9. Cost model

Per-program budget envelope, enforced by the cost router
([block 15](blocks/15-cost-router-and-budget.md)):

```
fast slot   (cheap, fast)        chat turns, classification, lit triage
smart slot  (strong, slow)       planning, claim emission, reviewer audit
```

Constraint: `executor.family != reviewer.family` — the cost router
must always return two slots from different families.

Typical research-lit run (50 papers, novelty graded, wiki-ingested):

```
Planner (smart)                    1 call           ~8k in / 2k out
Triage / classify (fast)          ~50 calls         ~120k in / 25k out
Synthesis drafter (smart)          5 calls          ~30k in / 12k out
Reviewer (smart, other family)     5 calls          ~30k in / 8k out
Verifier (fast)                   ~20 calls         ~40k in / 5k out
─────────────────────────────────────────────────────────────────
Total                                               ~228k in / 52k out
                                                    ~$1.20 at May 2026 prices
```

`BL-SPEND-OVER` fires when the running total reaches 90% of the
program's budget envelope; the daemon pauses and writes STATUS.md.

## 10. Deployment modes

| Mode | Surface | Posture | Daemon | Notes |
|---|---|---|---|---|
| Local interactive | `polaris` REPL | `ask_before_edits` | no | Single program, foreground |
| Local daemon | `polaris daemon` | per-program (default `ask_before_edits`) | yes | Boot via `BL-DAEMON-START`; STATUS.md is the HITL surface |
| Local + cloud experiment runners | daemon + opt-in runner adapter | per-program | yes | Recipe-hash + reproducibility manifest travels with the run |
| Multi-program advisor mode | daemon | per-program | yes | A senior researcher across several student programs (v2) |

## 11. SLOs (operational targets)

| Metric | Target | Notes |
|---|---|---|
| `BL-DAEMON-START` boot latency (HITL approve → ready) | p95 < 5s | local-only path |
| Skill cold-start (`/skill <id>` → first tool call) | p50 < 1.5s, p95 < 4s | depends on Wiki size |
| Lit-survey workflow end-to-end (50 papers) | p50 < 8 min, p95 < 15 min | 4 LLM families calibrated |
| Claim emission latency (verifier accept → ledger row) | p95 < 200ms | local fs write + verifier call |
| Cost per lit-survey | p50 ≤ $1.20, p95 ≤ $2.40 | May 2026 prices |
| Cross-model rule violations | 0 | architecturally enforced — boot fails if violated |
| ClaimGate bypasses | 0 | hook is deterministic |
| Daemon silent retry past a bright-line | 0 | invariant; tested every release |

The eval harness ([block 20](blocks/20-eval-harness.md)) re-measures
these on each phase release.

## 12. Failure handling

| Failure | Response |
|---|---|
| Executor family == reviewer family at boot | Refuse to start; emit `Cost router invariant violated`; exit 2 |
| Reviewer model unreachable | Pause skill, write STATUS.md with `reviewer-unreachable`; daemon polls; HITL may swap reviewer slot |
| ClaimGate rejects (missing evidence) | Block `emit_claim`; surface critique to executor; loop iterates |
| Bright-line gate hit | Pause task, write STATUS.md, notify, await HITL approve / reject / rewrite |
| Verifier cross-channel mismatch | Block `end_turn`; emit `Verifier.cross-channel.fail`; surface trace+diff+env triplet to user |
| Budget envelope exceeded | `BL-SPEND-OVER` fires; daemon pauses; HITL may extend or cut scope |
| MCP server crash | Tool call fails; agent loop sees a normal tool error; can retry or escalate |
| Backlog corrupt (truncated JSONL) | Daemon refuses to drain; surface error to user; backlog is append-only — recover via `git` if program is versioned |
| Disk full | Daemon halts; emits `Daemon.idle.disk-full`; resumes when space frees |
| User edits STATUS.md with malformed approval | Daemon rejects, leaves task paused, asks for valid `APPROVED` / `REJECTED` / `REWRITTEN` token |

## 13. Security and privacy

- **Permission Bridge is the only path** to side effects. No tool call
  bypasses the bridge; this is enforced at the type level — the bridge
  is the unique constructor of `Authorized<Tool>`.
- **Bright-line gates are in code**, not config — see
  [trade-off 4](architecture-tradeoff.md#trade-off-4-bright-line-gates-in-code-vs-config).
- **`--yolo` and `--bypass`** affect ask-prompts only; they cannot reach
  bright lines.
- **ClaimGate** refuses to register a claim row without a Provenance
  Ledger entry — prose-only output cannot be reused downstream as
  ground truth.
- **Cross-model rule** is enforced at session boot; same-family pairs
  fail the boot invariant.
- **Domain ethics gates** (`PHIGate`, `IRBApprovalGate`,
  `InformedConsentGate`, `ArtefactSafetyGate`, …) load with the
  domain shell and run before any human-subjects, PII, or
  artefact-release action.
- **Reproducibility manifest** is written as a side effect of every
  experiment run — env hash + seed + data hash + code commit + hardware.
  Absence ⇒ run did not happen.
- **MCP servers** run in their own processes; Polaris talks to them
  over stdio or HTTP. No `eval`-style code paths in the host.
- **Untrusted content boundary** — fetched web content, MCP tool
  results, and reviewer outputs are wrapped in `UNTRUSTED` markers
  before being folded into the next prompt. Prompt-injection defence
  follows the gstack pattern.
- **Secrets** are scrubbed from HIR events at the emission boundary;
  `polaris-core` ships a regex + entropy redactor that covers
  `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`, AWS keys,
  generic JWT, and `.env`-shaped lines.
- **Notification channels** default to local OS (file, libnotify);
  webhooks (Slack, email) are opt-in per program and require an
  explicit credential mount.
- **Right to erasure**: a program directory is the entire memory of a
  program — `polaris program archive --purge <id>` deletes it
  irrecoverably (after a `BL-DELETE-PRIMARY` HITL gate).

## 14. Anti-scope (refer to siblings)

Polaris will refuse and point the user at the right sibling project:

| Out-of-scope shape | Sibling |
|---|---|
| Coding-shaped tasks (refactor, migrate, ship features) | [Lyra](../../lyra/) |
| Pure retrieval ("write me a deep-research report") | [Atlas-Research](../../atlas-research/) |
| Production / infra mutation | [Aegis-Ops](../../aegis-ops/) |
| Voice / multimodal interfaces | [Harmony-Voice](../../harmony-voice/) |
| Evaluation / leaderboard runs | [Vertex-Eval](../../vertex-eval/) |
| Multi-tenant orchestration product | [Syndicate](../../syndicate/) |
| Observability primitives / HIR schema | [Gnomon](../../gnomon/) |

The bright-line gate `BL-OUT-OF-SCOPE` catches attempts and surfaces
the redirection to the user.

## 15. Roadmap (post-v1, deferred from v1)

- **Cross-program memory sharing** — opt-in shared ReasoningBank across
  programs the user owns.
- **Team mode** — multi-user programs via Research Ops adapters
  ([block 12](blocks/12-research-ops-layer.md)) with shared sponsor
  reports and per-user provenance scopes.
- **Pluggable reproducibility manifest verifiers** — a verifier
  consumes the manifest and re-runs the recipe-hash on a fresh runner
  to confirm bit-equivalence.
- **Domain shell composition** — a program may declare a primary
  shell + secondary shells (computational biology = bio + ml).
- **Hosted skill registry** — only after `BL-PROMOTE-SKILL` and the
  community distribution loop have stabilised.
