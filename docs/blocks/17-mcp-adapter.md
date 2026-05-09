---
title: "Block 17: MCP adapter"
description: Connects external Model Context Protocol servers as typed tools.
---

# 17 · MCP adapter

## What it is

A bridge between Polaris's internal Tool registry and external
[Model Context Protocol](https://modelcontextprotocol.io/) servers.
Discovers MCP servers from `policy.yaml`, fetches their tool manifests,
and registers each tool under a namespaced id (`mcp:<server>:<tool>`).

## Why it exists

So Polaris can use the existing MCP ecosystem (search, code execution,
browser automation, Zotero, etc.) without reimplementing each provider.

## Invariants enforced

- MCP tool calls go through the [Permission Bridge](07-permission-bridge-research-edition.md)
  like any other tool.
- A server that fails to advertise a manifest is refused at load time —
  no silent partial registrations.
- MCP credentials live in the OS keychain, never in `policy.yaml`.

## Relation to other blocks

- Adds tools to: [09 (skill engine)](09-skill-engine.md) registry.
- Driven by: [01 (loop)](01-agent-loop.md).

## Phase status

- **Phase 1f**: ships when the first workflow needs an external MCP
  server (web search / arXiv / OpenAlex).
