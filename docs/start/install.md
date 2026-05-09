---
title: Install
description: How to install Polaris's eight packages, build the docs, and run the smoke tests.
---

# Install Polaris

Polaris is a Python monorepo. Eight packages live under `packages/`; you install
them all editable in a single `make install` step.

## Prerequisites

- Python 3.11 or later.
- `make` (BSD or GNU — both work).
- A terminal that can render UTF-8 and basic ANSI colors (any modern terminal).

## Editable install (recommended for development)

```bash
cd projects/polaris
make install-dev
```

`install-dev` adds dev tools (`ruff`, `pyright`, `pytest`) and the docs
dependencies (`mkdocs-material`, `pymdown-extensions`).

## Verify

```bash
make test       # pytest across all packages
make docs       # mkdocs build --strict
make ci         # lint + typecheck + test + docs
```

All four commands should exit zero on a fresh clone of Phase 0.

## What gets installed

| Package | Console scripts |
|---|---|
| `polaris-core` | (none — library only) |
| `polaris-cli` | `polaris` |
| `polaris-daemon` | (Phase 7) |
| `polaris-domains` | (none — library only) |
| `polaris-skills` | (none — library only) |
| `polaris-evals` | (Phase 1g) |
| `polaris-mcp` | (Phase 1f+) |
| `polaris-ops` | (Phase 7) |

## Phase 0 caveat

`polaris` (the CLI) only knows how to print its own version. The interactive
REPL ships in Phase 1e. The smoke tests verify that every package imports
cleanly; they do not yet exercise real workflows.
