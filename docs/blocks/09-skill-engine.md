---
title: "Block 09: Skill engine"
description: Discovers SKILL.md files, parses frontmatter, exposes them as typed tools.
---

# 09 · Skill engine

See [ADR-005](../concepts/adrs/adr-005-skill-format.md).

## What it is

A loader + registry + dispatcher. At session start it walks
`projects/polaris/skills/` (and any extra skill paths) for `SKILL.md` files,
parses frontmatter, validates the schema, and registers each skill in the
runtime tool registry.

If the skill has a sibling `skill.py`, the engine binds that as the
implementation. If not, the skill is a prompt-only workflow and the engine
synthesises a tool that simply hands the body to the executor model.

## Why it exists

So shipping a new capability does not require shipping new code, and so
that the runtime can validate skill contracts at load time instead of at
crash time.

## Invariants enforced

- Frontmatter must validate against the v1 schema (see ADR-005).
- Skill ids are unique across the loaded skill set.
- A skill that declares `reviewer: required` cannot be dispatched in
  daemon mode without a reviewer model configured.

## Relation to other blocks

- Driven by: [01 (loop)](01-agent-loop.md).
- Source for: [10 (skill auto-creator)](10-skill-auto-creator.md).

## Phase status

- **Phase 1d**: ships frontmatter v1, the loader, and the dispatcher.
