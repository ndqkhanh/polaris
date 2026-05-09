---
title: "Phase 13 — Cost discipline (zero-cost monitoring + minimal toolset audit)"
description: Bring 24/7 daemon operation to ~$0.10 per cycle by adopting Deep Researcher Agent's zero-cost monitoring, bounded-constant memory mode, minimal-toolset workers, and per-cycle cost ledger.
---

# Phase 13 — Cost discipline

P0–P7 ships a daemon (`polaris-daemon`) with idle policies but no
quantitative cost discipline. The Deep Researcher Agent paper
(arXiv:2604.05854) shows that genuinely-24/7 autonomous operation
turns on cost engineering: $0.08 per 24h cycle vs $1.60 for a naive
polling agent (10–20× cost reduction). The recipe is a stack of
eight compositional engineering decisions; P13 internalises all of
them so Polaris can run economically across multi-month research
programmes.

## Scope

- **Zero-cost monitoring** (new
  `polaris_daemon.zero_cost_monitor`):
    - During long-running work (training, builds, web crawls), detect
      state via OS-level events instead of LLM polling:
        - `kill -0 $PID` (process liveness; one syscall).
        - `nvidia-smi` (GPU utilisation; rules out silent crashes).
        - `tail -50 train.log` (latest metrics for local logging).
    - Default `poll_interval: 900s` (15 min) — configurable per
      programme.
    - LLM is invoked **only** at state-transition events (process
      termination, dry-run failure, error pattern in log).
- **Bounded-constant memory mode** (new
  `polaris_core.memory.bounded_constant`):
    - Optional alternative to MEMTIER tiered memory for single-
      project deep iteration.
    - Tier 1: Brief (3,000 chars, immutable, human-authored).
    - Tier 2: Log (2,000 chars, agent-maintained, LRU-compacted):
        - Key Results section (≤ 1,200 chars; oldest entry evicted).
        - Recent Decisions section (max 15 entries; oldest evicted).
    - Total bounded at ≤ 5,000 chars regardless of runtime duration.
    - Selectable per programme via `polaris.yaml` setting
      `memory_mode: bounded`.
- **Minimal-toolset audit and refactor** (new
  `polaris_core.tools.toolset_audit`):
    - Audit existing skills' tool counts.
    - Each tool definition adds ~200 tokens to every API call.
    - Target: 3–5 tools per worker subagent (matching Deep Researcher
      Agent's pattern).
    - Generate per-skill recommendations; apply across the skill
      library in P13 cleanup pass.
- **Per-cycle cost ledger** (new
  `polaris_ops.cost_ledger`):
    - Match Deep Researcher Agent Table 2 format:
      `(phase, duration, calls, tokens, cost)` per cycle.
    - Aggregate to per-program and per-day reports in
      `~/.polaris/programs/<slug>/cost_ledger.jsonl`.
    - Surfaces in `polaris program status` and the future web UI
      (P14).
- **Anti-burn protection** (new
  `polaris_daemon.anti_burn`):
    - Exponential backoff on consecutive-cycle failures.
    - Cap cooldown at 30 min.
    - Emits `BL-SPEND-OVER` if anti-burn triggers more than 3 times
      in 24h (signal of a deeper failure mode).
- **HUMAN_DIRECTIVE.md mechanism** (extends existing daemon):
    - File at `~/.polaris/programs/<slug>/HUMAN_DIRECTIVE.md`.
    - Daemon consumes at start of each cycle with highest priority.
    - Archived with timestamp at
      `~/.polaris/programs/<slug>/directive_archive/`.
    - Mobile companion apps (P14) write to this file.
- **Prompt caching everywhere** (extends `polaris_core.models`):
    - System prompts + tool schemas + standing skill set marked as
      cached on supported providers (Anthropic, OpenAI, Bedrock).
    - The MEMTIER tiered memory's semantic-tier injection becomes
      cacheable when the program brief is stable.
- **Slim prompts** (cleanup):
    - Audit existing skill prompts — target < 500 tokens for
      orchestration-layer prompts (worker prompts can be longer).
    - State-trimming: redundant context removed before each call.

## Out of scope

- **Cross-cloud / multi-provider cost optimisation** (e.g.,
  cheapest-model-per-task router). The
  [`/docs/86-frugalgpt.md`](../../../docs/86-frugalgpt.md) /
  [`/docs/87-routellm.md`](../../../docs/87-routellm.md) /
  [`/docs/88-confidence-driven-router.md`](../../../docs/88-confidence-driven-router.md)
  patterns are out of scope for v2.0; reserve for a v2.x router
  enhancement.
- **GPU autoscaling and idle-shutdown across cloud providers**. The
  zero-cost-monitoring observation reduces *LLM* cost; reducing
  *compute* cost on idle GPUs is a separate operational concern.

## New bright lines

- **`BL-COST-CIELING`** — per-program monthly cost ceiling. Exceeding
  requires explicit re-authorisation. Sister to existing
  `BL-SPEND-OVER` (which is a daemon-level circuit breaker; this is a
  program-level cap).
- **`BL-MONITOR-DISABLED`** — disabling zero-cost monitoring (forcing
  LLM-driven polling) is itself a bright-line action; the cost
  consequences must be acknowledged.

## Acceptance criteria

- **Daemon cost in `bounded` memory mode + zero-cost monitoring**:
  ≤ $0.10 per 24h cycle for non-training-bound workloads (matches
  paper's $0.08 + 25% margin for verifier and reviewer hops).
- **Tool-overhead reduction**: existing skills audited; tool count
  reduced ≥ 30% on average without functionality loss. Validated by
  test-suite green-run on the reduced toolsets.
- **Anti-burn validated**: failure-injection test (deliberately
  break a tool to fail consecutive cycles) confirms backoff prevents
  > 5× cost spike.
- **HUMAN_DIRECTIVE responsiveness**: directive file consumed within
  one cycle (≤ 15 min default) with highest-priority handling.
- **Prompt cache hit rate**: ≥ 70% on stable-program runs (validated
  via provider-side metrics where available).
- **Cost ledger correctness**: spot-check 10 random cycles' ledger
  entries against provider invoices (when available); error ≤ 5%.

## Migration from existing P0–P7

The existing daemon idle policies (sleep / housekeeping / self-evolve
from P7) continue to work. P13 adds zero-cost monitoring as an
*orthogonal* substrate that engages whenever a long-running activity
runs — the daemon's outer scheduling decisions are unchanged.

The choice between MEMTIER tiered memory (P8) and bounded-constant
memory (P13) is per-program. Programs default to MEMTIER for multi-
month research; bounded-constant is selected for single-project
deep-iteration regimes (e.g., extended deep-learning experimentation
where the workload looks like Deep Researcher Agent's reference
deployment).

The minimal-toolset refactor is mechanical but cross-cutting: every
existing skill in `polaris_skills.builtin.*` is reviewed; each worker
subagent's tool list is trimmed to 3–5 essentials. This is the
single largest non-additive change in P13.

## Source artefacts

- [`/docs/160-deep-researcher-agent-24x7.md`](../../../docs/160-deep-researcher-agent-24x7.md)
- Zhang. 2026. *Deep Researcher Agent* (arXiv:2604.05854).
- Adjacent cost-economics chapters:
  [`/docs/86-frugalgpt.md`](../../../docs/86-frugalgpt.md),
  [`/docs/87-routellm.md`](../../../docs/87-routellm.md),
  [`/docs/88-confidence-driven-router.md`](../../../docs/88-confidence-driven-router.md).
- Adjacent operational chapters:
  [`/docs/24-observability-tracing.md`](../../../docs/24-observability-tracing.md),
  [`/docs/124-agent-level-production-patterns.md`](../../../docs/124-agent-level-production-patterns.md),
  [`/docs/125-system-level-production-patterns.md`](../../../docs/125-system-level-production-patterns.md).

## Estimated effort

~2–3 weeks. Zero-cost monitoring is ~1 week; cost ledger + anti-burn
are ~3 days; minimal-toolset audit + refactor is ~1 week (most of it
in cross-skill regression testing). HUMAN_DIRECTIVE plumbing is
~2 days.
