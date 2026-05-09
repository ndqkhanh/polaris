"""Polaris MCP adapter — source federation for v2.1 (P21).

v0.1.0 (Phase 0) was an empty marker. v0.2.0 (P21) ships the source
federation backbone:

- :class:`SourceServer` — protocol every source provider implements.
- :class:`SourceRegistry` — registers source servers and ranks them.
- :class:`SourceRouter` — routes a query to ranked sources, applies
  per-source budgets, honours circuit-breaker state, and returns a
  deduplicated list of :class:`Work` records.
- :class:`HashAddressedCache` — content-hashed disk cache for fetched
  bodies; surfaces tamper-evidence on re-fetch mismatch.
- :class:`CircuitBreaker` — per-source rate-limit + failure-mode tripping.

Three real source servers ship in v0.2.0:

- :mod:`polaris_mcp.servers.arxiv` — arXiv API (free, no key).
- :mod:`polaris_mcp.servers.openalex` — OpenAlex (free, no key, with
  optional polite-pool email).
- :mod:`polaris_mcp.servers.crossref` — Crossref REST (free, polite pool).

Every server speaks the same :class:`SourceServer` protocol, so the
router is transport-agnostic — direct API clients today, stdio MCP
servers tomorrow, with no router change.
"""
from __future__ import annotations

from .cache import HashAddressedCache
from .circuit_breaker import CircuitBreaker, CircuitState
from .registry import SourceRegistry
from .router import SourceRouter, SourceServer
from .schema import SOURCE_KINDS, Work

__version__ = "0.2.0"
__all__ = [
    "CircuitBreaker",
    "CircuitState",
    "HashAddressedCache",
    "SOURCE_KINDS",
    "SourceRegistry",
    "SourceRouter",
    "SourceServer",
    "Work",
    "__version__",
]
