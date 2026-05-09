---
title: "Phase 12 — Paper2Agent ingestion (paper → MCP server)"
description: New polaris-ingest package that auto-converts research-paper repositories into MCP-compatible tool servers, exposing each paper's methods as queryable tools inside Polaris.
---

# Phase 12 — Paper2Agent ingestion

Polaris's polymath thesis ("works across domains via pluggable
shells") implies absorbing the methods of the literature it surveys.
Paper2Agent (arXiv:2509.06917) demonstrates a 5-step pipeline that
turns a research paper's GitHub repository into a Model-Context-
Protocol-compatible tool server, in 30 minutes to 3 hours per paper at
~$15 amortised cost. The result: instead of reading a paper and
re-implementing its method, an agent can spin up a Paper Agent that
*runs the paper's actual code* on the user's data, with a
natural-language tool-call interface.

P12 lands a new top-level package, `polaris-ingest`, that brings this
capability inside Polaris. The existing `polaris-mcp` adapter
becomes the consumer of the generated MCP servers — no breaking
change to the MCP layer, just new servers it can load.

## Scope

- **New package** `packages/polaris-ingest/` with:
    - `pyproject.toml` (declares `polaris-ingest` 0.1.0).
    - `src/polaris_ingest/cli.py` — `polaris ingest <github_url>`.
    - `src/polaris_ingest/pipeline.py` — 5-step orchestration runner.
- **Five Markdown-defined ingestion subagents** (matching Paper2Agent's
  9-agent design, condensed):
    - **`tutorial_scanner.md`** — discovers tutorial materials in the
      repo. **Conservative inclusion bias**: when in doubt, exclude
      (`exclude-from-tools`). Filters: legacy/deprecated/outdated;
      `templates/` directory; only-Python-when-no-notebook-or-md.
    - **`tutorial_executor.md`** — runs each `include-in-tools`
      tutorial in an isolated `<repo_name>-env` Python environment;
      captures outputs and plots; validates end-to-end runnability.
    - **`tool_extractor.md`** — converts each runnable tutorial into a
      Python module of reusable tools, **strictly following Paper2Agent
      Discipline #10 (NEVER ADD PARAMETERS NOT IN TUTORIAL)** and
      **Discipline #6 (No mock data)**. Each tutorial → exactly one
      Python file; tools ordered as in the tutorial.
    - **`mcp_packager.md`** — wraps extracted tools as a single MCP
      server file (`src/<repo_name>_mcp.py`).
    - **`coverage_verifier.md`** — runs `pytest-cov` and `pylint`
      against the extracted tools; produces a coverage + quality
      report.
- **Optional `--benchmark` mode** (matches Paper2Agent §Step 5):
    - `benchmark_extractor.md` — extracts benchmark questions from
      executed tutorials.
    - `benchmark_solver.md` — uses the *generated Paper Agent* to
      answer the benchmark questions.
    - `benchmark_judge.md` — judges answers against tutorial
      expectations (cross-family from solver, per Polaris invariants).
- **Paper registry** (new
  `polaris_mcp.paper_registry`):
    - Maps paper-slug → MCP server path → status (active / archived /
      pending-verification).
    - Allows multiple versions of the same paper (`scanpy@v1.0.0`,
      `scanpy@v1.1.0`) to coexist when domain-specific methods change.
- **Auto-load policy** (new
  `polaris_mcp.auto_load`):
    - When a programme's domain shell matches a registered paper's
      domain, the orchestrator can auto-load relevant Paper MCPs into
      the active session — gated by `BL-MCP-AUTO-EXPOSE`.
- **Daemon integration** (extension of
  `polaris-daemon` idle policies):
    - New idle policy: `bibliography-watch`. Scans the program graph
      for cited-but-not-ingested papers; proposes ingestion candidates
      to the user; under `auto_mode`, runs ingestion under the
      per-program budget cap and `BL-INGEST-PAPER`.

## Output structure (per ingested paper)

Mirrors Paper2Agent's documented layout, adapted for Polaris:

```
~/.polaris/papers/<slug>/
  src/
    <repo_name>_mcp.py                # MCP server (Polaris loads this)
    tools/
      <tutorial_file>.py              # One module per tutorial
  <repo_name>-env/                    # Isolated uv venv
  repo/<repo_name>/                   # Cloned source repo
  reports/
    coverage/                         # pytest-cov reports
    quality/pylint/                   # Pylint analysis
    coverage_and_quality_report.md
    tutorial-scanner.json             # Inclusion decisions + reasoning
    executed_notebooks.json           # Execution summary
    benchmark_questions.csv           # Optional --benchmark
    benchmark_results.csv             # Optional --benchmark
  notebooks/
    <tutorial_file>/
      <tutorial_file>_execution_final.ipynb
      images/
  paper.provenance.md                 # Polaris-style provenance sidecar
```

## Out of scope

- **Cross-paper meta-agent composition**. Each Paper Agent is per-
  paper. Composing multiple Paper MCPs into a higher-level workflow is
  done at the Polaris orchestration layer (existing CrewAI-style
  Crews), not inside `polaris-ingest`.
- **Paywalled or private repos without API keys**. Ingestion requires
  a public GitHub repository (or an explicit API key passed via
  `--api`). Repositories that depend on proprietary data or hardware
  are flagged as partial-ingestion.
- **Ingestion of non-Python papers**. Initial release focuses on
  Python codebases (matching Paper2Agent's scope). Future releases
  may extend to R / Julia / etc.

## New bright lines

- **`BL-INGEST-PAPER`** — invoking ingestion runs *arbitrary tutorial
  code* in a sandbox. Even though the sandbox is isolated (Docker by
  default in P14), the bright line ensures HITL confirmation for any
  third-party-repo execution in non-yolo postures.
- **`BL-MCP-AUTO-EXPOSE`** — auto-loading a generated MCP into the
  active session requires explicit per-programme approval (the
  programme's `polaris.yaml` must enable
  `auto_load_paper_mcps: true`).

## Acceptance criteria

- **Successful ingestion across all 6 domain shells**: at least one
  reference paper per shell ingested with all extracted tools passing
  pytest-cov ≥ 80% and pylint ≥ 7.0.
- **Per-ingestion cost** ≤ $20 (Paper2Agent published $15; +30%
  margin for Verifier hops).
- **Verifier compatibility**: every generated MCP server's tool docs
  pass through `polaris_skills.builtin.verifier` without removal of
  core tool definitions (validates that ingestion produces
  source-grounded artefacts).
- **Hot-loaded paper MCPs reduce literature-survey hallucination
  rate**: ≥ 30% reduction on a held-out 50-question benchmark
  comparing "agent reads paper text" vs "agent uses Paper MCP."
- **Discipline #10 audit**: random sample of 20 extracted tools
  manually checked against original tutorial code. Zero parameters
  added that the tutorial did not specify.

## Migration from existing P0–P7

The existing `polaris-mcp` adapter is the *consumer* of generated MCP
servers — it does not change. The new `polaris-ingest` package is the
*producer*. Users / daemon decide when to ingest; the resulting MCP
servers are loaded through the same MCP plumbing that already serves
external MCP servers.

For programs that don't need ingestion, `polaris-ingest` is purely
additive — no code path changes.

## Source artefacts

- [`/docs/162-paper2agent-reimagining-papers-as-agents.md`](../../../docs/162-paper2agent-reimagining-papers-as-agents.md)
- Miao, Davis, Pritchard, Zou. 2025. *Paper2Agent* (arXiv:2509.06917).
- Companion benchmark repo: https://github.com/jmiao24/Paper2AgentBench.
- Hosted Paper MCPs (AlphaGenome, Scanpy, TISSUE).
- Adjacent: [`/docs/07-model-context-protocol.md`](../../../docs/07-model-context-protocol.md),
  [`/docs/04-skills.md`](../../../docs/04-skills.md).

## Estimated effort

~4–6 weeks. Largest single item is the isolated-environment
infrastructure (uv venv per paper repo, dependency resolution edge
cases, GPU-vs-CPU-only paper handling). The 5-step pipeline itself
is ~2 weeks. Coverage + quality verification is ~1 week. Domain-shell
integration is ~1 week.
