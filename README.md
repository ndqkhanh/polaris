# Polaris — Autonomous Research & Insight Agent

> A long-running, polymath research partner. Polaris owns the **whole** research
> lifecycle (program design → discovery → experiments → writing → submission →
> rebuttal → release → impact), works across domains (ML, biomedical, math,
> physics, social science, engineering) via pluggable domain shells, runs
> autonomously in a daemon loop with bounded authority and bright-line gates,
> and grows by accumulating program-graph memory and auto-creating new skills
> from its own outcome logs.

Polaris is an independent project — its own runtime, its own skills, its own
memory. It is inspired by [ARIS](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep)
and the patterns proven in sibling project [Lyra](../lyra/), but it does not
depend on either.

## Status

**Phases 1-7 complete — full end-to-end research-assistant baseline.**

What works today:

- **Core runtime (P1).** Agent loop drives a cross-family executor +
  reviewer pair. Permission Bridge classifies every side effect against
  20 bright-line gates (publish, mass-email, large-run, delete-primary,
  PII, camera-ready, daemon-start, …) and supports a
  `pre_approved_kinds` registry for HITL-confirmed escalations.
  Hook bus + ClaimGate enforce "no claim leaves the runtime without a
  provenance row".
- **Memory (P1).** Program Graph, Research Wiki, ReasoningBank, and
  Provenance Ledger all persist as filesystem-first JSONL/markdown.
- **First workflow + evals (P1).** `research-lit` skill runs a
  literature survey end-to-end with cross-family reviewer audit.
  `polaris-evals` ships faithfulness, claim-coverage, and cross-model
  invariant scoring inside a `run_program_evals()` harness.
- **CLI (P1).** Four-mode taxonomy (`edit_automatically`,
  `ask_before_edits`, `plan_mode`, `auto_mode`), slash-command UX,
  and an `auto_mode` heuristic router.
- **ML domain (P2).** `MLShell` (evidence kinds, citation styles, four
  ethics gates), `LabNotebook`, `BudgetTracker`, and an
  `experiment-lifecycle` skill that drives design → run → analyse →
  emit-claim with a deterministic recipe-hash.
- **Writing & submission (P3).** `polaris_skills.writing` Document
  primitives, `AnonymityGate` + `EmbargoGate`, and bright-lined
  `submit_arxiv` / `submit_openreview` / `submit_conference` skills,
  glued together by `draft-preprint` (also `draft-blog-post`,
  `draft-talk-outline`).
- **Pre-research (P4).** `idea-triage` (adversarial novelty /
  feasibility / impact scoring), `program-init` (root + questions +
  tasks + budget cap), and bright-lined `draft-grant` (with
  `submit_grant` and `submit_irb`).
- **Post-acceptance (P5).** `respond-to-reviews` (per-comment
  evidence locator + render-letter gate), `camera-ready` with
  `BL-CAMERA-READY-SHIP` and `BL-RETRACTION`, `track-impact` log,
  and `archive-program` snapshot with per-file SHA-256 manifest.
- **Other domains (P6).** Built-in shells for biomed, math, physics,
  social, and engineering, each with domain-specific citation styles
  and ethics gates (`PHIGate`, `IRBApprovalGate`,
  `ProofImportClosureGate`, `SimulationDeterminismGate`,
  `InformedConsentGate`, `ArtefactSafetyGate`).
- **Daemon + self-evolve + ResearchOps polish (P7).** `polaris-daemon`
  with file-backed `TaskQueue`, retry policy, and idle policies
  (sleep / housekeeping / self-evolve), gated by `BL-DAEMON-START`.
  `polaris_skills.auto_creator` detects repeating tool patterns,
  proposes candidate `SKILL.md`, runs a held-out eval gate, and
  promotes under `BL-PROMOTE-SKILL`. `polaris-ops` adds budget alerts
  (`BL-SPEND-OVER`) and a content-digest extension to
  `HandoffPackage`.

See [`CHANGELOG.md`](CHANGELOG.md) for the full per-phase deliverable
list and [`docs/research/roadmap.md`](docs/research/roadmap.md) for
the original phase plan.

## What's actually in the box (today)

```
projects/polaris/
  README.md                 you are here
  SOUL.md                   north star + persona
  CHANGELOG.md              what shipped, in order
  Makefile                  install / test / lint / docs / ci
  pyproject.toml            workspace marker (real packages live below)
  mkdocs.yml                docs site config (MkDocs Material)
  packages/
    polaris-core/              runtime: loop, memory, perms, hooks, obs, skills
    polaris-cli/               interactive REPL (4-mode taxonomy)
    polaris-daemon/            long-running daemon + scheduler + bright-line gates
    polaris-domains/           pluggable domain shells (ml, bio, math, physics, social, eng)
    polaris-skills/            built-in skill library (Python + Markdown)
    polaris-evals/             workflow + program eval harness
    polaris-mcp/               MCP adapter for external tools
    polaris-ops/               ResearchOps: compute, IRB, collab, sponsor
  skills/                   top-level Markdown SKILL.md library (ARIS-style portability)
  templates/                NARRATIVE.md, PROGRAM_PLAN.md, EXPERIMENT_PLAN.md, etc.
  wiki/                     schema + seed for the program graph
  docs/                     MkDocs Material site source
  tests/                    cross-package integration tests
```

## Quick start

```bash
cd projects/polaris

# Install all packages editable + dev tools
make install-dev

# Run the test suite (360 tests across the 8 active packages)
make test

# Build the docs site (strict mode)
make docs
```

If your local Python is older than 3.11 (the project's declared
minimum), you can still run the tests against the source tree by
exporting the per-package source directories on `PYTHONPATH`:

```bash
PYTHONPATH=$(printf 'packages/%s/src:' \
  polaris-core polaris-cli polaris-daemon polaris-domains \
  polaris-skills polaris-evals polaris-mcp polaris-ops) \
  python3 -m pytest packages -q
```

This is the workflow used in the development sandbox where Python
3.11+ is unavailable; production deployments should use 3.11+.

### Try the lit-survey workflow

```bash
python3 -c "
from pathlib import Path
from polaris_core.models import CrossModelPair, MockExecutor, MockReviewer, ScriptedResponse, ToolCallRequest
from polaris_skills.workflows.lit_survey import run
from polaris_skills.builtin.research_lit.tools import LiteratureCorpus, CorpusPaper

corpus = LiteratureCorpus()
corpus.add(
    CorpusPaper('p-1', 'Title', 'Body of the paper.'),
    terms=['demo'],
)

# Build a scripted executor that walks the canonical sequence...
# (see packages/polaris-skills/tests/test_workflow_lit_survey.py for a
# complete script).
"
```

For the real LLM-driven version, swap `MockExecutor` for a
provider-backed model (Phase 2 deliverable).

## Reading order

1. [`SOUL.md`](SOUL.md) — what Polaris is for.
2. [`docs/index.md`](docs/index.md) — landing page.
3. [`docs/concepts/adrs/`](docs/concepts/adrs/) — five foundational decisions.
4. [`docs/blocks/`](docs/blocks/) — one page per architectural block (stubs in P0).

## License

MIT (see [`LICENSE`](LICENSE)).
