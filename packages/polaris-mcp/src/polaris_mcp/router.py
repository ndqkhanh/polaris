"""Source router — fan out a query, dedupe results, honour budgets.

The router is intentionally thin. It ranks the registered sources for
a given ``(domain, query, budget)`` triple, calls each enabled server
respecting its circuit-breaker state, deduplicates results by
canonical id, and returns up to ``limit`` works.

Each ``SourceServer`` is a Protocol (duck-typed). Servers in
:mod:`polaris_mcp.servers` ship with v0.2.0; users can plug in their
own (e.g. an MCP stdio bridge) by implementing the protocol.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Protocol

from .registry import RegisteredSource, SourceRegistry
from .schema import Work


class SourceServer(Protocol):
    """The contract every source server implements.

    Servers are *cheap* to call when the answer is in cache and
    *expensive* when it isn't. Both cases the router handles uniformly.
    """

    @property
    def kind(self) -> str: ...

    def search(self, query: str, *, limit: int = 10) -> list[Work]: ...


@dataclass
class RouterStats:
    sources_called: int = 0
    sources_short_circuited: int = 0
    raw_results: int = 0
    deduped_results: int = 0
    elapsed_seconds: float = 0.0
    per_source: dict[str, dict[str, Any]] = field(default_factory=dict)


class SourceRouter:
    """Federation router across registered source servers."""

    def __init__(self, registry: SourceRegistry) -> None:
        self._registry = registry

    def search(
        self,
        query: str,
        *,
        limit: int = 10,
        kinds: tuple[str, ...] | None = None,
        per_source_limit: int = 10,
    ) -> tuple[list[Work], RouterStats]:
        """Run ``query`` against the enabled sources and return up to ``limit`` deduped works.

        ``kinds`` optionally restricts which sources participate (e.g. when a
        domain shell hands a priority list). When omitted, all enabled sources
        are queried in registry priority order.
        """
        start = time.time()
        stats = RouterStats()
        ordered = self._select(kinds)

        seen: dict[str, Work] = {}
        order: list[str] = []

        for source in ordered:
            per: dict[str, Any] = {"results": 0, "ok": False, "short_circuited": False}
            stats.per_source[source.kind] = per
            if not source.breaker.allow():
                stats.sources_short_circuited += 1
                per["short_circuited"] = True
                continue
            try:
                rows = source.server.search(query, limit=per_source_limit)  # type: ignore[attr-defined]
            except Exception:  # noqa: BLE001 — surface to breaker, not propagate
                source.breaker.record_failure()
                continue
            source.breaker.record_success()
            stats.sources_called += 1
            per["ok"] = True
            per["results"] = len(rows)
            stats.raw_results += len(rows)
            for w in rows:
                cid = w.canonical_id
                if cid not in seen:
                    seen[cid] = w
                    order.append(cid)

        deduped = [seen[c] for c in order][:limit]
        stats.deduped_results = len(deduped)
        stats.elapsed_seconds = time.time() - start
        return deduped, stats

    def _select(self, kinds: tuple[str, ...] | None) -> list[RegisteredSource]:
        rows = list(self._registry.enabled())
        if kinds is not None:
            order_index = {k: i for i, k in enumerate(kinds)}
            rows = [r for r in rows if r.kind in order_index]
            rows.sort(key=lambda r: (order_index[r.kind], r.priority))
        else:
            rows.sort(key=lambda r: r.priority)
        return rows


__all__ = ["RouterStats", "SourceRouter", "SourceServer"]
