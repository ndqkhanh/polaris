---
title: "Phase 14 — Surfaces + Gateway (DeerFlow 2.0 patterns)"
description: New polaris-gateway and polaris-surfaces packages adding LangGraph-compatible API, multi-runtime OAuth, six IM channels, three sandbox modes, web UI, mobile companion, and a setup-wizard / doctor command.
---

# Phase 14 — Surfaces + Gateway

P0–P7 ships an excellent CLI for power users (the four-mode taxonomy)
but excludes mobile-first researchers, IM-driven workflows, and
cross-runtime integrations. DeerFlow 2.0
([163](../../../docs/163-deer-flow-revisited-may-2026.md)) demonstrates
the right surface stack for a "super agent harness" that competes
with closed-source products: LangGraph-compatible Gateway API, six IM
channels, multi-runtime OAuth (Claude Code, Codex CLI ACP, Anthropic,
OpenAI, OpenRouter, …), three sandbox execution modes (Local /
Docker / Kubernetes), LangSmith + Langfuse tracing, and a setup
wizard with diagnostic doctor.

P14 adopts these patterns wholesale into two new packages:
`polaris-gateway` (the API and integration layer) and
`polaris-surfaces` (web UI, IM channels, mobile companion).

## Scope

### `polaris-gateway` (new package)

- `src/polaris_gateway/api.py` — FastAPI server.
- `src/polaris_gateway/langgraph_compat.py` — `/api/langgraph/*` path
  surface so existing LangGraph clients can drive Polaris without
  modification.
- `src/polaris_gateway/native.py` — `/api/*` native route table
  exposing Polaris-specific endpoints (program list / signal /
  describe / cancel; memory query; cost ledger; bright-line audit).
- `src/polaris_gateway/auth/`:
    - `claude_oauth.py` — Claude Code OAuth integration; reads
      `CLAUDE_CODE_OAUTH_TOKEN`, `ANTHROPIC_AUTH_TOKEN`,
      `~/.claude/.credentials.json`.
    - `codex_acp.py` — OpenAI Codex CLI ACP adapter (via
      `npx -y @zed-industries/codex-acp`).
    - `anthropic.py`, `openai.py`, `openrouter.py`,
      `gemini.py`, `bedrock.py` — direct API-key auth.
- `src/polaris_gateway/tracing/`:
    - `langsmith.py` — LangSmith integration.
    - `langfuse.py` — Langfuse integration.
    - `both_providers.py` — send to both simultaneously.
- `src/polaris_gateway/sandbox/`:
    - `local.py` — runs sandbox code directly on host (trusted
      programs only).
    - `docker.py` — isolated Docker containers (default for
      production).
    - `kubernetes.py` — provisioner-service-driven Kubernetes pods
      (multi-tenant deployments).

### `polaris-surfaces` (new package)

- `src/polaris_surfaces/web/` — web UI (Next.js or Astro):
    - Implements Polaris's existing four-mode CLI taxonomy in the
      browser.
    - Memory inspector (per-program episodic timeline + semantic
      facts).
    - Cost ledger dashboard.
    - Bright-line audit log viewer.
    - Provenance ledger viewer.
- `src/polaris_surfaces/channels/`:
    - `telegram.py` — Bot API long-polling (easiest to set up).
    - `slack.py` — Socket Mode (no public IP needed).
    - `feishu.py` — WebSocket (Lark/Feishu).
    - `wechat.py` — Tencent iLink long-polling.
    - `wecom.py` — WebSocket (WeChat Work).
    - `dingtalk.py` — Stream Push WebSocket.
    - Per-channel session config (per-user assistant routing,
      recursion limits, context flags).
- `src/polaris_surfaces/mobile/`:
    - `shared_protocol.py` — HUMAN_DIRECTIVE write + cycle-status
      read protocol.
    - `ios/` — companion app (Expo or native) writing
      `HUMAN_DIRECTIVE.md` and reading cost-ledger / status.
    - `android/` — same.

### CLI extensions (`polaris-cli`)

- `src/polaris_cli/setup_wizard.py` — `polaris setup`. Interactive:
  LLM provider, search backend, sandbox mode, tracing, channels, OAuth
  integrations. Generates minimal `polaris.yaml` and writes keys to
  `.env`. Takes ~2 min.
- `src/polaris_cli/doctor.py` — `polaris doctor`. Verifies:
    - Python version, Node.js version (for surfaces).
    - Config validity (`polaris.yaml`, `.env`).
    - Model API reachability (per provider).
    - Sandbox readiness (Docker / K8s connectivity).
    - MCP server health (registered Paper MCPs from P12 + external).
    - Channel auth tokens (per enabled channel).
    - Provides actionable fix hints per failure.

### Deployment sizing guidance (documentation)

Adopt DeerFlow 2.0's explicit hardware-requirement table verbatim,
customised to Polaris workloads. Add to
`docs/start/deployment-sizing.md`:

| Target | Starting point | Recommended |
|---|---|---|
| Local evaluation | 4 vCPU, 8 GB RAM, 20 GB SSD | 8 vCPU, 16 GB RAM |
| Docker development | 4 vCPU, 8 GB RAM, 25 GB SSD | 8 vCPU, 16 GB RAM |
| Long-running server | 8 vCPU, 16 GB RAM, 40 GB SSD | 16 vCPU, 32 GB RAM |

## Out of scope

- **Voice channels** (Twilio, telephone bots). Polaris is text-first;
  voice is a future enhancement.
- **Native desktop app**. Web UI works in any browser; native desktop
  is unnecessary for the v2.0 target.
- **HuggingFace Space template**. Reserved for a v2.1 release once
  the gateway + surfaces are operationally stable.

## New bright lines

- **`BL-CHANNEL-INVITE`** — adding a new IM-channel session to a
  programme (e.g., adding a Slack workspace) requires HITL.
- **`BL-PUBLIC-DEPLOY`** — deploying Polaris on a publicly-accessible
  endpoint (HuggingFace Space, public web service) is a bright-line
  given the bright-line surface area exposed to anonymous traffic.
- **`BL-OAUTH-TOKEN-ROTATE`** — rotating an OAuth token used to drive
  the agent is a substantive credential change requiring HITL
  acknowledgement (since it changes who the agent acts as).

## Acceptance criteria

- **All 6 IM channels working end-to-end** with a "hello research"
  round-trip test (user sends a research question via channel; agent
  responds with a brief; HUMAN_DIRECTIVE delivery confirmed).
- **LangGraph compatibility**: existing LangGraph client test suite
  passes against the `/api/langgraph/*` surface.
- **`polaris doctor` correctness**: catches and explains 100% of
  common setup failures on a 20-scenario test grid (missing API key,
  invalid config, unreachable model API, sandbox not configured, MCP
  server unreachable, channel token expired, OAuth misconfigured,
  …).
- **Web UI feature parity with CLI**: all four modes
  (`edit_automatically`, `ask_before_edits`, `plan_mode`,
  `auto_mode`) selectable in the browser; programme list and status
  inspectable.
- **Tracing dual-provider mode**: traces successfully written to both
  LangSmith and Langfuse simultaneously; no data loss.
- **Setup wizard < 2 minutes**: timed test on a fresh install
  completes a working configuration in ≤ 120 seconds.

## Migration from existing P0–P7

Existing CLI continues to work — `polaris-cli` is unchanged in its
public command surface. P14 *adds* the gateway and surfaces alongside
the CLI; nothing is removed. Existing programmes that drive Polaris
via the CLI continue uninterrupted; new deployments can opt into the
gateway / surfaces as needed.

The OAuth integrations (Claude Code, Codex ACP) are particularly
important for adoption: they let teams already on those runtimes
attach Polaris as an additional layer without managing yet another
API key.

## Source artefacts

- [`/docs/163-deer-flow-revisited-may-2026.md`](../../../docs/163-deer-flow-revisited-may-2026.md)
- Adjacent harness-comparison chapters:
  [`/docs/29-dive-into-claude-code.md`](../../../docs/29-dive-into-claude-code.md),
  [`/docs/52-dive-into-open-claw.md`](../../../docs/52-dive-into-open-claw.md),
  [`/docs/61-archon-harness-builder.md`](../../../docs/61-archon-harness-builder.md),
  [`/docs/64-lobehub-ai-framework.md`](../../../docs/64-lobehub-ai-framework.md),
  [`/docs/144-build-your-own-harness.md`](../../../docs/144-build-your-own-harness.md),
  [`/docs/145-comparing-coding-harnesses.md`](../../../docs/145-comparing-coding-harnesses.md).
- Codex ACP adapter: `@zed-industries/codex-acp` on npm.
- LangGraph: https://langchain-ai.github.io/langgraph/.

## Estimated effort

~6–8 weeks. The web UI is the long pole (~3–4 weeks); IM channels
are ~2 weeks (each ~2–3 days, parallelisable); gateway API + auth +
tracing is ~2 weeks; setup wizard / doctor is ~1 week. Mobile
companion app is opt-in for v2.0; can ship as a v2.1 enhancement.
