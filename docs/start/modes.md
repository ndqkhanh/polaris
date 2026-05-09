---
title: The four modes
description: Polaris ships the same four-mode taxonomy as Lyra v3.6 — edit_automatically, ask_before_edits, plan_mode, auto_mode.
---

# The four modes

Polaris's interactive REPL ships the same four-mode taxonomy as
[Lyra v3.6](../../../lyra/CHANGELOG.md): a permission-flavoured set of
modes, not a behavioural one. The mode you are in describes **how
aggressively Polaris edits** — not what kind of work it is doing.

| Mode | Permission posture | When to use |
|---|---|---|
| `edit_automatically` | `normal` (writes land) | Default. Fast iteration on a known problem. |
| `ask_before_edits` | `strict` (confirm each write) | Mid-paper changes, anything you want to read before it lands. |
| `plan_mode` | `read-only` (no writes fire) | Exploring a new direction; producing a plan. |
| `auto_mode` | router (per turn) | Let Polaris classify each prompt into one of the other three. |

## Switching modes

```bash
/mode                       # shows the current mode
/mode plan_mode             # switch
/mode list                  # enumerate
```

Tab cycles in the safe order: `edit_automatically` → `plan_mode` →
`ask_before_edits` → `auto_mode`. (Two write-capable modes never sit
adjacent in the cycle.)

## Legacy names

The legacy names (`agent`, `plan`, `debug`, `ask`, `build`, `run`,
`explore`, `retro`) remap to the canonical names above so muscle memory
keeps working. There is no separate `debug` mode any more — debugging is
a skill loaded from `auto_mode` or `ask_before_edits`.

## Phase 0 reality check

The REPL is not implemented yet. The first version ships in Phase 1e and
will port the Lyra v3.6 mode contract verbatim, including the legacy
remap, Tab cycle, and permission alignment.
