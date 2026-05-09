---
name: domain-shells
description: Per-domain conventions — ML / biomedical / math / physics.
---
# Domain Shells

Each shell overrides default conventions while active:

- **ML** — uses Vertex-Eval Pass^k for reliability claims; cites
  benchmarks; flags leakage risk.
- **Biomedical** — pairs with Helix-Bio's faithfulness gate +
  dual-use safety; ontology-grounded claims required.
- **Math** — pairs with Quanta-Proof's Lean toolchain; every
  theorem claim machine-checked.
- **Physics** — units required; error propagation tracked; theory-
  fit weighted into confidence.

Cross-domain claims (e.g. "applying RL to drug discovery") require
*both* shells active and pass *both* shells' bright-line gates.
