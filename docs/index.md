---
title: Welcome to Polaris
description: >-
  Polaris is an autonomous polymath research assistant. This site walks you
  from "what is it?" to "I can extend the runtime" in roughly the order
  a new reader needs.
hide:
  - toc
---

# Polaris — an autonomous research partner you can read

**A**utonomous **R**esearch and **I**nsight **A**gent. Polaris is a long-running
research partner whose unit of attention is a **research program**, not a
single paper. It owns the full lifecycle (program design through release and
impact tracking), works across domains via pluggable shells, and runs
continuously under bright-line gates with cross-model adversarial review.

```bash
pip install polaris
polaris
```

That is the entire onboarding goal for v1. (Phase 0 ships a scaffold; the
real REPL lands in Phase 1e.)

---

## What's actually in the box (today)

```mermaid
graph LR
    User([You / Advisor])
    CLI["polaris-cli<br/>4-mode REPL<br/>scheduler hooks"]
    Daemon["polaris-daemon<br/>backlog scheduler<br/>bright-line escalation"]
    Core["polaris-core<br/>agent loop<br/>memory + perms + hooks"]
    Domains["polaris-domains<br/>ml / bio / math / physics<br/>social / engineering"]
    Skills["polaris-skills<br/>research workflow library"]
    Ops["polaris-ops<br/>compute + IRB + collab + sponsor"]

    User --> CLI
    User --> Daemon
    CLI --> Core
    Daemon --> Core
    Core --> Domains
    Core --> Skills
    Core --> Ops
```

- **Independent runtime.** No dependency on Lyra. We mirror patterns where
  they're proven (4-mode taxonomy, Permission Bridge, ReasoningBank,
  HIR observability) but the code is fresh.
- **Cross-model adversarial review.** Architecturally enforced: the
  reviewer must be a different model family than the executor. Self-play
  is a blind spot Polaris does not enter.
- **Provenance is structural.** No claim leaves the system without a row
  in the Provenance Ledger linking it to evidence and a verifier verdict.
- **Daemon-first.** Polaris is meant to run continuously, picking the next
  viable task from a program backlog and escalating only on bright-line
  gates.
- **Domain-pluggable.** ML is the first shell, but the runtime is
  domain-agnostic — bio, math, physics, social science, and engineering
  ship as peer shells.

---

## Where to read next

- New reader: [Get Started → Install](start/install.md), then
  [Your first program](start/first-program.md), then
  [The four modes](start/modes.md).
- Why-it-looks-like-this: [Concepts → ADRs](concepts/adrs/index.md). Five
  pages, ten minutes each.
- How it's wired: [Architectural blocks](blocks/index.md). Twenty pages,
  one per major component. Phase 0 ships stubs; each block fills in as
  the corresponding code lands.
- What does and doesn't ship today: [`CHANGELOG.md`](https://github.com/polaris-contributors/polaris/blob/main/CHANGELOG.md).
