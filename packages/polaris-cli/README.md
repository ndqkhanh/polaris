# polaris-cli

The Polaris interactive REPL. Ships the four-mode taxonomy ported from
[Lyra v3.6](../../../lyra/CHANGELOG.md):

| Mode | Posture |
|---|---|
| `edit_automatically` | Permission posture `normal`. Edits land. |
| `ask_before_edits` | Permission posture `strict`. Confirm each write. |
| `plan_mode` | Read-only. No write tools fire. |
| `auto_mode` | Heuristic router that picks one of the other three per turn. |

Legacy aliases (`agent`, `plan`, `debug`, `ask`, `build`, `run`,
`explore`, `retro`) remap to the canonical names above.

## Phase 0 status

The CLI command `polaris` exists but only prints the version. The interactive
REPL ships in Phase 1e.
