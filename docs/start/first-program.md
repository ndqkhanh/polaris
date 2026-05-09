---
title: Your first program
description: From zero to a tracked research program in five commands. (Reads as a preview of Phase 1.)
---

# Your first program

A research **program** is Polaris's primary unit of attention. A program lives
under `.polaris/programs/<slug>/`, has a Program Graph, a backlog, and a set of
domain shells loaded.

This page is a **preview** of Phase 1 commands. Phase 0 only ships the
scaffold; the commands below land in Phase 1e (REPL) and Phase 1f
(`research-lit`).

## The five-command intro

```bash
# 1. Install Polaris (Phase 0 — done)
pip install polaris

# 2. Initialise a program (Phase 1f)
polaris init "factorized gap in discrete diffusion language models" \
  --domain ml \
  --executor claude \
  --reviewer deepseek

# 3. Run a literature survey, end-to-end (Phase 1f)
polaris run research-lit
#   -> ingests papers into the wiki
#   -> emits LIT_SURVEY.md with claim-bound citations
#   -> reviewer (different family) audits the report
#   -> writes the audit verdict to the Provenance Ledger

# 4. Inspect the program graph (Phase 1f)
polaris graph stats
#   programs: 1, papers: 23, ideas: 0, experiments: 0, claims: 41

# 5. Hand off to the daemon (Phase 7)
polaris daemon start --program "factorized-gap-discrete-diffusion-lms"
#   -> picks the next viable task from the backlog
#   -> escalates on bright-line gates
#   -> updates STATUS.md every 10 minutes
```

## What lives under `.polaris/`

```
.polaris/
  policy.yaml            # bright-line gates, executor/reviewer pair, budget caps
  programs/
    <slug>/
      PROGRAM.md         # human-readable summary
      backlog.jsonl      # ordered task list
      graph/             # Program Graph (papers, ideas, experiments, claims, edges)
      wiki/              # Research Wiki entries
      provenance.jsonl   # Provenance Ledger
      reasoning_bank/    # distilled lessons
      runs/              # per-execution traces (HIR events)
```

Everything is filesystem-first and human-readable. You can `git diff` your
program just like you'd `git diff` a codebase.

## Phase 0 reality check

Today, none of those commands exist. `polaris --version` is the only thing the
CLI does. This page exists so you can see where we're going.
