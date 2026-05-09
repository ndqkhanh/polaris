# Polaris — May-2026 Upgrade Stub

> Companion to [`../CROSS_PROJECT_UPGRADE_PLAN_2026.md`](../CROSS_PROJECT_UPGRADE_PLAN_2026.md).
> Per the cross-project matrix, Polaris is **W2** — long-running
> research lifecycle pairs with Lyra v3.7 routines (L37-8).

## Headline gap (vs 2026 SOTA)

- **No `bundle/`** — daemon + ResearchOps + skill catalog + bright-lines
  not packaged.
- **Daemon not exposed as Lyra routine** — Polaris's daemon loop is
  exactly Lyra v3.7 L37-8 routines (`cron + webhook + http_api`); the
  bundle should declare the daemon as a routine so Lyra schedules it.
- **20 bright-line gates not surfaced** — Polaris's bright-lines are
  the project's safety substrate; under L311-1, they should fire as
  Lyra hook events with exit-code blocking.

## Smallest upgrade

```text
polaris/bundle/
├── bundle.yaml
├── persona.md
├── skills/
│   ├── 01-research-lifecycle.md
│   ├── 02-submission-engine.md
│   ├── 03-self-evolve.md
│   ├── 04-research-ops.md
│   ├── 05-bright-lines.md
│   └── 06-domain-shells.md     # ML / biomedical / math / physics
├── tools/
│   └── mcp_server.py          # daemon + ops + skill registry
├── memory/
│   └── seed.md                # default research conventions
├── evals/
│   ├── golden.jsonl           # full-lifecycle traces
│   └── rubric.md
└── verifier/
    └── checker.py             # bright-line gate verifier
```

## Lyra routine declaration

The bundle's manifest declares the daemon as a routine:

```yaml
# bundle.yaml — appended
routines:
  - kind: cron
    name: polaris-daemon
    schedule: "*/15 * * * *"   # every 15 min
    handler: skills/04-research-ops.md
```

Lyra v3.7 L37-8 picks this up at install and registers it.

## Bright-line surface

Each of Polaris's 20 bright-lines emits a `polaris.bright_line.{name}`
event on `LifecycleBus`; Lyra hooks subscribe to gate execution.

## Test plan

- 10+ tests covering bundle validation, routine registration,
  bright-line emission + block, full-lifecycle smoke run, and
  domain-shell switching.

## Sequencing

W2 — depends on Lyra v3.7 L37-8 (routines) + v3.11 L311-4 + L311-5.

## Related Lyra phases

- L37-8 Routines — daemon registration.
- L311-1 Agent Teams runtime — bright-line events as hook gates.
- L311-4 SourceBundle — bundle contract.
