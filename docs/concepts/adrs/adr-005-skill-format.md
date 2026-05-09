---
title: "ADR-005: Skill format = Markdown SKILL.md + optional Python"
description: Skills are Markdown-first for portability, with an optional typed Python tool module behind them.
---

# ADR-005: Skill format = Markdown SKILL.md + optional Python tool

- **Status**: Accepted (Phase 0).
- **Date**: 2026-05-03.

## Context

There are two prevailing conventions for "skills":

- **ARIS-style** — every skill is a single Markdown file. Maximum
  portability (any LLM can read it), zero install, no framework.
- **Lyra-style** — skills are typed Python modules with a Markdown
  description. Maximum runtime safety (typed args, validation, observability)
  but every skill needs code.

Each is right for a different audience. ARIS authors are researchers who
want to fork-and-edit a Markdown file and have a new skill in five
minutes. Lyra authors are systems engineers who want type safety and
observability.

Polaris's audience is both.

## Decision

**Every Polaris skill is a `SKILL.md` file. A skill MAY also have a Python
tool module behind it; if the Python module exists, the runtime uses it.
If only the Markdown exists, the runtime treats the skill as a
prompt-only workflow.**

Layout:

```
skills/
  research-lit/
    SKILL.md            # required — frontmatter + body
    skill.py            # optional — typed Python tool
    examples/           # optional
    eval/               # optional — golden corpus for the skill
```

`SKILL.md` frontmatter (Phase 0 sketch — formalised in Phase 1d):

```yaml
---
id: research-lit
description: |
  Multi-source literature survey with novelty grading and wiki ingestion.
domain: any
inputs:
  - name: topic
    type: string
    required: true
outputs:
  - LIT_SURVEY.md
  - wiki entries (papers/*, edges/*)
triggers:
  - "literature survey"
  - "lit review"
permission: ask_before_edits   # default mode this skill expects
reviewer: required             # cross-model reviewer must run before output
---
```

## Consequences

**Easier**:

- A researcher can fork a SKILL.md, change three lines, and ship a new
  skill in five minutes — no build step.
- A systems engineer can wrap a flaky skill in typed Python without
  changing the SKILL.md contract.
- Mixed skill libraries (some Python-backed, some Markdown-only) work
  out of the box. The Skill Engine doesn't care.

**Harder**:

- Two ways to author means two failure modes (broken Python vs broken
  Markdown). The Skill Engine has to fail loudly on both.
- Frontmatter schema is a contract we're locking in early; future skills
  must respect it.
- Some validation that's free in Python (typed args) has to be enforced
  by the Skill Engine for Markdown-only skills.

## Alternatives rejected

- **(A) Markdown only (ARIS).** Loses runtime type safety, costs us the
  observability story.
- **(B) Python only (Lyra).** Loses the five-minute fork-and-edit story.
- **(C) JSON-Schema-only contract.** Less readable than YAML
  frontmatter; hard to embed example output. YAML frontmatter is the
  format ARIS proved is readable at scale.
