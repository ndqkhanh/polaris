---
name: research-ops
description: Daemon-driven operations — budget alerts, lifecycle watchers, cron entry point.
---
# Research Ops

The daemon entry point. Runs every 15 min under Lyra v3.7 routines
(`schedule: "*/15 * * * *"`). Per-tick:

1. Check lifecycle queue for items past their deadline.
2. Check budget alerts (cost-per-week, cost-per-domain).
3. Trigger any scheduled lifecycle transitions.
4. Emit `polaris.tick.{ok|warn|alert}` summarizing the tick.

**Budget rules:**

- Each domain shell has a per-week cost budget.
- Crossing 80% of weekly budget emits `polaris.budget.warn`.
- Crossing 100% pauses non-critical experiments (rebuttals continue).
