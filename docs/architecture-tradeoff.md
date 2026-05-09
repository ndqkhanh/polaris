---
title: Polaris — Architecture Trade-offs
description: >-
  The ten architectural commitments from `architecture.md`, each as an explicit
  trade-off — what we chose, what we rejected, what it costs, and what breaks
  outside the design envelope.
---

# Polaris — Architecture Trade-offs

Each commitment in [`architecture.md`](architecture.md) is a choice with a
cost. This page records the alternative we rejected and the price we agreed
to pay. ADR references point to the canonical decision record under
[`concepts/adrs/`](concepts/adrs/index.md).

## Trade-off 1: Independent runtime vs depend on Lyra

**Chosen:** Polaris ships its own runtime under `packages/polaris-core/`.
No `polaris_*` package imports `lyra_*`. Where Lyra has solved a problem,
we mirror the pattern (class shapes, file formats, naming) but write
fresh code. See [ADR-001](concepts/adrs/adr-001-independent-runtime.md).

**Alternative:** Depend on `lyra-core` as a library, or fork Lyra.

**Why independent:** Lyra is a coding harness; Polaris is a research
harness. Their hot paths will diverge — cross-model adversarial review is
non-optional in Polaris and optional in Lyra; bright-line gates protect
human-subjects research, not pull-request merges; the Program Graph is
not a coding artifact. A shared runtime would force every change to
consider both surfaces.

**Cost:** ReasoningBank, Permission Bridge, Skill Engine, HIR — all get
fresh implementations. Two codebases to maintain; bug fixes do not
auto-propagate. Mitigated by mirroring the *shape* (frontmatter schema,
event kinds, mode names) so a reader who knows one knows the other.

**Fallback:** Extract a shared `harness-core` package once we have shipped
a few real workflows and the seams are obvious. Out of scope for v1
(ADR-001 alternative C).

---

## Trade-off 2: Cross-model adversarial pair vs same-family critic

**Chosen:** Executor and reviewer are required to be **different model
families**. The runtime refuses to start if `executor.family ==
reviewer.family`. Skills with `reviewer: required` cannot ship a claim
until the reviewer audits it. See
[ADR-002](concepts/adrs/adr-002-cross-model-adversarial-pair.md).

**Alternative:** Same-family critic (cheaper, one API key) or no
reviewer at all (cheapest).

**Why different family:** Self-play is a dominant blind spot in
research-shaped tasks. CRITIC and Self-Refine literature both show that
same-family critics inherit the executor's confabulation patterns —
narrative fluency without verification. A different family catches more
of the failures the executor is most likely to make.

**Cost:** ~1.4–1.8× token cost on reviewer-required skills; two API keys
and two vendor relationships per deployment; cost router complexity to
keep both slots populated. Mitigated by the slot router
([block 15](blocks/15-cost-router-and-budget.md)) that pairs a fast slot
from one family with a smart slot from another and amortises the second
API across the program.

**Fallback:** None. ADR-002 is foundational; relaxing it would change
what Polaris is for.

---

## Trade-off 3: Program-as-memory-unit vs paper-as-memory-unit

**Chosen:** Memory is keyed by **research program** — a multi-month
agenda — not by paper or session. A program holds a Program Graph,
Research Wiki, ReasoningBank, and Provenance Ledger. See
[ADR-003](concepts/adrs/adr-003-program-graph.md).

**Alternative:** Per-paper memory (one folder per submitted paper) or
per-session memory (one folder per REPL invocation, ARIS-style).

**Why program:** Real research is long-running and multi-paper. Tending
a program over months — picking the next viable experiment from a
backlog, escalating only on bright lines — needs cross-paper context
the per-paper or per-session model loses. A literature survey done in
month one should still be readable in month nine.

**Cost:** Program directories grow large (hundreds of MB after a year
of active use). The TTL-decayed Wiki and append-only Provenance Ledger
need a periodic compaction policy. Mitigated by the daemon's
`housekeeping` idle policy ([block 13](blocks/13-daemon-and-scheduler.md)).

**Fallback:** Per-paper programs are a valid degenerate case — start a
program, ship one paper, archive it. The ratio of overhead to value is
worse, but the runtime supports it.

---

## Trade-off 4: Bright-line gates in code vs config

**Chosen:** A short, named list of irreversible-action classes is
**fixed in code**. Twenty gates ship today (`BL-PUBLISH`, `BL-MASS-EMAIL`,
`BL-LARGE-RUN`, `BL-DELETE-PRIMARY`, `BL-PII`, `BL-CAMERA-READY-SHIP`,
`BL-RETRACTION`, `BL-DAEMON-START`, `BL-PROMOTE-SKILL`, `BL-SPEND-OVER`,
…). Users can add stricter overrides via `policy.yaml`; they cannot
remove gates. `--yolo` and `--bypass` do not affect bright lines. See
[ADR-004](concepts/adrs/adr-004-bright-line-gates.md).

**Alternative:** Gates in `policy.yaml`, fully user-configurable.

**Why in code:** Configurable safety is unsafe. Users under deadline
pressure will disable gates to ship; supply-chain attackers will edit
`policy.yaml` to disable a gate before mailing. Code-level gates make
"the daemon emailed my PI" impossible without a code change reviewable
in version control.

**Cost:** Adding a new gate requires a Polaris release. False-positive
gates (paranoid blocking of legitimate actions) require a release to
loosen. Mitigated by the `pre_approved_kinds` registry — HITL-confirmed
escalations register a one-shot bypass for a specific action class
without weakening the global rule.

**Fallback:** None for the global rule. The `pre_approved_kinds`
registry is the escape valve.

---

## Trade-off 5: ClaimGate as deterministic hook vs prompt instruction

**Chosen:** The ClaimGate runs as a `PostToolUse(emit_claim)` hook
([block 08](blocks/08-hooks-and-claim-gate.md)). It refuses to write the
claim row unless the Provenance Ledger has an entry linking it to
evidence and a verifier verdict. **Deterministic code, not prompt
discipline.**

**Alternative:** Prompt the executor: "always cite your sources."

**Why deterministic:** Prompt-side discipline is unenforceable. The
executor will, occasionally, emit prose claims without provenance — and
prose-only output will, occasionally, be reused downstream. A hook
running in deterministic Python rejects the write at the point of
emission; the failure is loud and the recovery is "go gather evidence
and try again."

**Cost:** Every claim emission pays one Provenance Ledger write + one
verifier call; the executor needs to learn the "fetch evidence first,
then call `emit_claim`" pattern; tooling tax for skills authors. Mitigated
by the skill template (`emit_claim_with_evidence`) and a
`research-lit`-shaped happy path the executor has seen many times.

**Fallback:** None. Provenance is structural by ADR — no opt-out.

---

## Trade-off 6: Filesystem-first JSONL/MD vs database

**Chosen:** Program Graph, Research Wiki, ReasoningBank, Provenance
Ledger, and the daemon's `TaskQueue` are JSONL or markdown on disk. No
databases in the critical path.

**Alternative:** SQLite (or pgvector / Chroma) as primary memory.

**Why filesystem:** Any tool that can `cat`, `grep`, or `jq` can audit
Polaris state. A graduate student can open `papers.jsonl` in their
editor and fix a typo; a sponsor auditor can `grep` the Provenance
Ledger for a specific claim id. No "export from Polaris into a format
my reviewer can read." Crash recovery is `git reset` — the canonical
state is plain files, atomically committed.

**Cost:** Scale ceiling at the working-set size that fits a single
research program (months, not years of full-org history). No
out-of-the-box semantic search across the Wiki. Mitigated by the
optional Chroma index for the Wiki (read-through cache, never primary)
and by the housekeeping idle policy that prunes TTL-expired entries.

**Fallback:** Drop in pgvector for cross-program semantic search if a
team mode requires it (out of scope for v1).

---

## Trade-off 7: Domain shells as peers vs ML-first hierarchy

**Chosen:** `MLShell`, `BioShell`, `MathShell`, `PhysicsShell`,
`SocialShell`, `EngShell` are peers. Each declares its own evidence
kinds, citation styles, and ethics gates (`PHIGate`, `IRBApprovalGate`,
`ProofImportClosureGate`, `SimulationDeterminismGate`,
`InformedConsentGate`, `ArtefactSafetyGate`). The runtime kernel makes
no assumptions about ML.

**Alternative:** ML-first kernel with bio/math/etc. as plugins on top
(the obvious shape given that ML shipped first).

**Why peers:** ML-leaderboard thinking does not transfer to bio (RCT
power calculation), math (proof-import closure), or social science
(IRB-approved instrument). A kernel that bakes in "benchmarks are
evidence" is an ML harness pretending to be polymath. Treating each
domain as a peer shell forces the kernel to be honest about what it
assumes.

**Cost:** Each new domain is a real shell, not a config flag. Six shells
to maintain; cross-domain programs (e.g. computational biology) require
either picking one shell per program or implementing a multi-shell
program (deferred to v2). Mitigated by a small shared `DomainShell`
protocol — adding a seventh shell is two days, not two weeks.

**Fallback:** A program may load a peer shell as a "secondary" for one
operation (e.g. an ML program calling into the math shell to validate a
proof step), but the program's primary shell is single-valued.

---

## Trade-off 8: Daemon-first vs per-command

**Chosen:** Polaris is meant to run continuously. `polaris daemon start`
reads the backlog, picks the next viable task under the program's
posture, and on bright-line escalation pauses, writes `STATUS.md`, and
notifies. See [block 13](blocks/13-daemon-and-scheduler.md).

**Alternative:** Per-command invocation (ARIS-style overnight loop, or
no daemon at all).

**Why daemon:** "Polaris runs and grows over time" needs a scheduler. A
research program runs continuously over months; per-command invocation
forces the user to drive the cadence, which defeats the autonomy the
gates were designed to safely enable.

**Cost:** Daemon-mode posture risk — an unattended process with the
ability to run experiments and write artifacts is a real thing to think
about. Mitigated by the daemon defaulting to `ask_before_edits`,
`BL-DAEMON-START` requiring HITL approval at boot, and bright-line
escalations always pausing. The daemon never silently retries past a
bright-line gate.

**Fallback:** A REPL-only deployment (no daemon) is a supported
configuration for users who don't want continuous operation. The
backlog and scheduler are no-ops; the user drives every task.

---

## Trade-off 9: Auto-grown skill library vs hand-curated only

**Chosen:** The skill auto-creator runs as an idle policy in the daemon.
It detects repeating tool patterns, drafts a candidate `SKILL.md`, runs
a held-out eval, and only promotes under `BL-PROMOTE-SKILL` (HITL). See
[block 10](blocks/10-skill-auto-creator.md).

**Alternative:** Hand-curated library only — skills ship in the package,
nothing is learned at runtime.

**Why auto-grow:** Polaris is meant to be useful in domains we did not
predict. The hand-curated library covers the canonical research-shaped
operations (lit-survey, experiment-lifecycle, draft-preprint, …); the
auto-creator covers the long tail. Without it, the system stays static
while the user's program evolves.

**Cost:** Held-out eval cost per candidate; risk of bad-skill
accumulation; pruning loop required every N promotions. Mitigated by
the `BL-PROMOTE-SKILL` HITL gate (no skill silently joins the library)
and the held-out eval (no skill promotes that doesn't beat the
no-skill baseline by a configurable margin).

**Fallback:** Disable the `self-evolve` idle policy in the daemon
config. The auto-creator goes silent; the library stays hand-curated.

---

## Trade-off 10: Markdown SKILL.md + optional Python vs pure-Markdown or pure-Python

**Chosen:** Every Polaris skill is a `SKILL.md` file. A skill MAY also
have a Python tool module behind it; if it exists, the runtime uses it.
If only Markdown exists, the runtime treats the skill as a prompt-only
workflow. See [ADR-005](concepts/adrs/adr-005-skill-format.md).

**Alternative:** ARIS-style Markdown only (max portability), or
Lyra-style Python only (max safety).

**Why both:** Polaris's audience is both researchers (who want to fork
a Markdown file and ship in five minutes) and systems engineers (who
want type safety and observability). The runtime doesn't pick.

**Cost:** Two failure modes (broken Python vs broken Markdown); the
Skill Engine has to enforce frontmatter type-checks for Markdown-only
skills (free in Python, manual in Markdown). Frontmatter schema is a
contract we're locking in early. Mitigated by a strict
`SKILL.md` validator on package install and by the eval gate
(`BL-PROMOTE-SKILL`) catching skills whose Markdown contract drifts
from the implementation.

**Fallback:** Treat a broken Python module as a Markdown-only skill at
runtime (with a warning). The reverse — treating a broken Markdown file
as a Python-only skill — is rejected; the SKILL.md is the contract.

---

## Rejected alternatives

### Fork Lyra and rename it
Rejected. Even more code to maintain than independent runtime, with no
clear win over pattern-mirroring. ADR-001 alternative B.

### Self-play (executor reviews its own output)
Rejected as a fundamental design rule. ADR-002. Self-play blind spots
are the exact failure mode the cross-model adversarial pair exists to
prevent. The runtime refuses to boot a same-family pair.

### One global memory, no program scope
Rejected. ADR-003. A reviewer auditing a sponsor report needs the
provenance for the *specific program* they are auditing, not a
cross-program soup. Programs are directories on disk for a reason.

### User-configurable bright-line gates
Rejected. ADR-004 alternative A. Configurable safety is unsafe;
deadline-stressed users disable gates. The `pre_approved_kinds`
registry is the only escape valve.

### Vector DB as primary memory
Rejected. The Research Wiki uses an optional Chroma index as a
read-through cache, never as the canonical store. ADR-001 mirror-rule
applies: we copy Lyra's three-tier memory shape but make the
filesystem authoritative.

### ML-first kernel with bio/math/etc. as plugins
Rejected. Trade-off 7. The kernel must be domain-agnostic; ML-shaped
assumptions in core would force every other domain to fight the
runtime. ML happens to ship first because we built it first, not
because it is privileged.

### Coding-shaped tasks (refactor / migration / lint)
Rejected. Out of scope. Polaris detects coding-shaped work and points
the user at [Lyra](../../lyra/). The runtimes are siblings, not
overlapping.

### Hosted SaaS / multi-tenant control plane
Rejected for v1. Programs are local directories; the daemon is a
per-user process. Team collaboration arrives via Research Ops
adapters ([block 12](blocks/12-research-ops-layer.md)), not a control
plane. Out of scope; revisit if a team mode makes the case.

### Skill marketplace
Rejected for v1. Community distribution via Git repos +
`BL-PROMOTE-SKILL`. A hosted registry adds supply-chain risk
proportional to its convenience and we are not yet ready to underwrite
that.

### Cross-program memory sharing by default
Rejected. ReasoningBank is opt-in shareable across programs; the
Program Graph and Provenance Ledger are program-scoped on purpose. A
sponsor auditing program A should not see leaked claims from program B.

### Real-time streaming output during a task
Rejected. Streaming partial claims without verifier or ClaimGate
clearance defeats provenance. Users see progress (graph nodes
appearing, percentages) but claims land only post-verification.

---

## What breaks outside the design envelope

- **Coding-shaped tasks.** Polaris refuses (e.g. "refactor this repo")
  and points the user at Lyra. The runtime is not a generalist; the
  bright-line gate `BL-OUT-OF-SCOPE` exists for this case.
- **Adversarial sources.** Polaris's Verifier is calibrated for the
  research literature, not for actively-spoofed sources. A program
  whose evidence base is being adversarially manipulated is outside
  the verifier's design envelope; the runtime will warn and require a
  human-in-the-loop escalation.
- **Massive corpora exceeding the budget cap.** A program with a
  literature base too large for the configured retrieval budget will
  hit the cap and emit a structured "coverage gap" claim. The runtime
  refuses to silently truncate.
- **Live, breaking events.** Polaris is calibrated for verifiable
  evidence over time; breaking-news contexts have unstable trust tiers
  the verifier cannot assess. The runtime declines or warns.
- **Real-time conversational UX.** Polaris works in artifacts. A user
  who wants chat with their research output gets the artifacts and a
  follow-up program, not a chat session.
- **One-shot questions.** "Tell me about X" without a program is
  technically possible (degenerate per-paper program) but the
  overhead-to-value ratio is bad. Use [Atlas-Research](../../atlas-research/)
  for retrieval-shaped questions.
- **Production mutation / ops actions.** Polaris does not push to
  production, deploy services, or modify infrastructure. That is
  [Aegis-Ops](../../aegis-ops/). The bright-line gate
  `BL-OUT-OF-SCOPE` covers attempts.
- **Voice or multimodal interaction.** Out of scope. Use
  [Harmony-Voice](../../harmony-voice/) for voice-shaped surfaces.
