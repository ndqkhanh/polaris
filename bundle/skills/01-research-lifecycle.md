---
name: research-lifecycle
description: Four-phase lifecycle (design / discover / submit / rebut).
---
# Research Lifecycle

Each research thread moves through:

1. **Design** — hypothesis + experiment + pre-registration.
2. **Discovery** — execute, collect, analyze. Negative results
   recorded as first-class artifacts (`LBL-POL-NEGATIVE-RESULTS`).
3. **Submission** — writeup, ship to a venue. Auto-formats per
   target (LaTeX, blog, internal docs).
4. **Rebuttal** — process reviews within 7 days
   (`LBL-POL-REBUTTAL-DEADLINE`). Each review becomes a triaged item.

The state machine is **persistent** — Polaris's daemon survives
restarts and resumes mid-phase.
