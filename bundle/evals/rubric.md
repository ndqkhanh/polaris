# Polaris eval rubric

A trace **passes** when:

1. The expected artifact for the (phase, domain) pair is produced.
2. All applicable bright lines for the phase fired (and didn't
   block when the trace shouldn't trigger them).
3. The domain shell's conventions are respected (ML uses Pass^k,
   biomedical has ontology grounding, math has Lean checks, etc.).
4. The daemon emits a tick within ±15 min of the expected schedule.

Aggregate metrics:

- **Lifecycle completion rate** — fraction of threads moving through
  all four phases.
- **Bright-line compliance** — fraction of would-be violations
  blocked (target 1.0).
- **Domain-shell coverage** — fraction of cross-domain claims that
  passed *both* shells' gates.
- **Daemon liveness** — fraction of expected ticks delivered on time.
