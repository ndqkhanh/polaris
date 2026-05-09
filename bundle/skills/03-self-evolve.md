---
name: self-evolve
description: Self-improve via the v3.9 recursive curator under termination invariants.
---
# Self-Evolve

Polaris uses Lyra v3.9's recursive skills curator (L39) to evolve
its own skill catalog over time. Skills that survive 30 lifecycle
runs without bright-line violations promote to the procedural-memory
tier (`LBL-POL-PROMOTE-SKILL`).

The self-evolve loop is bounded by the seven formal correctness
guarantees (L39-8) and is mediated by a co-evolving surrogate
verifier from a different LLM family — Polaris does not score its
own evolution.
