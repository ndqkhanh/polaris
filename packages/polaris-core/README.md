# polaris-core

The Polaris kernel. Stateless library code consumed by every other package.

## Responsibilities

| Module | Responsibility |
|---|---|
| `polaris_core.loop` | The agent loop (model -> tool -> observe -> repeat) with cross-model reviewer hook |
| `polaris_core.models` | LLM provider abstraction; enforces the executor/reviewer different-family invariant |
| `polaris_core.memory` | Program Graph + Research Wiki + ReasoningBank + Provenance Ledger |
| `polaris_core.permissions` | Permission Bridge + bright-line gates |
| `polaris_core.hooks` | Pre/post tool hooks + ClaimGate hook |
| `polaris_core.skills` | Skill Engine: discover SKILL.md, parse frontmatter, expose as tools |
| `polaris_core.observability` | HIR event stream + cost ledger |
| `polaris_core.tools` | Tool ABC, registry, typed argument validation |

## Phase 0 status

Empty package skeleton. The smoke test imports the module to verify the
install graph works. Real code lands in Phase 1.
