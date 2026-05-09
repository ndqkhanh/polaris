"""Tools for the ``lit-search-multi`` skill.

P21 ships the federated implementation. The tool calls the
:class:`SourceRouter` from ``polaris_mcp`` against the registered
source servers (arXiv + OpenAlex + Crossref by default). Results are
returned as JSON-serialisable Work payloads so the agent loop can
fold them back without leaking framework internals.
"""
from __future__ import annotations

import json
from typing import Any

from polaris_core.tools import Tool, ToolError
from polaris_mcp import SourceRegistry, SourceRouter
from polaris_mcp.servers import ArxivServer, CrossrefServer, OpenAlexServer

# Module-level default registry so a session can call
# ``MultiSearchTool()`` without wiring everything by hand. Tests can
# replace this with their own registry by calling ``set_router``.
_DEFAULT_REGISTRY: SourceRegistry | None = None
_DEFAULT_ROUTER: SourceRouter | None = None


def default_router() -> SourceRouter:
    """Return (lazily creating) the module-level default router."""
    global _DEFAULT_REGISTRY, _DEFAULT_ROUTER
    if _DEFAULT_ROUTER is None:
        reg = SourceRegistry()
        reg.register(kind="arxiv", server=ArxivServer(), priority=10,
                     description="arXiv preprint server (free, no key)")
        reg.register(kind="openalex", server=OpenAlexServer(), priority=20,
                     description="OpenAlex 250M+ scholarly works (free)")
        reg.register(kind="crossref", server=CrossrefServer(), priority=30,
                     description="Crossref REST DOI metadata (free)")
        _DEFAULT_REGISTRY = reg
        _DEFAULT_ROUTER = SourceRouter(reg)
    return _DEFAULT_ROUTER


def set_router(router: SourceRouter) -> None:
    """Replace the module-level default router (used by tests)."""
    global _DEFAULT_ROUTER
    _DEFAULT_ROUTER = router


class MultiSearchTool(Tool):
    """``multi_search(query, limit?, kinds?)`` — federated literature search."""

    def __init__(self, router: SourceRouter | None = None) -> None:
        super().__init__(
            name="multi_search",
            description=(
                "Federated literature search over arXiv + OpenAlex + Crossref. "
                "Returns deduplicated Work records ranked across registered sources."
            ),
        )
        self._router = router

    def run(self, arguments: dict[str, Any]) -> str:
        query = arguments.get("query", "")
        if not isinstance(query, str) or not query.strip():
            raise ToolError("multi_search: 'query' must be a non-empty string")
        limit_arg = arguments.get("limit", 10)
        try:
            limit = max(1, min(int(limit_arg), 50))
        except (TypeError, ValueError) as exc:
            raise ToolError("multi_search: 'limit' must be an int 1..50") from exc
        kinds = arguments.get("kinds")
        if kinds is not None:
            if not isinstance(kinds, (list, tuple)) or not all(isinstance(k, str) for k in kinds):
                raise ToolError("multi_search: 'kinds' must be a list/tuple of strings")
            kinds_t = tuple(kinds)
        else:
            kinds_t = None

        router = self._router or default_router()
        works, stats = router.search(query, limit=limit, kinds=kinds_t)
        return json.dumps(
            {
                "query": query,
                "limit": limit,
                "kinds": list(kinds_t) if kinds_t else None,
                "results": [w.to_json() for w in works],
                "stats": {
                    "sources_called": stats.sources_called,
                    "sources_short_circuited": stats.sources_short_circuited,
                    "raw_results": stats.raw_results,
                    "deduped_results": stats.deduped_results,
                    "elapsed_seconds": round(stats.elapsed_seconds, 4),
                    "per_source": stats.per_source,
                },
            },
            ensure_ascii=False,
            sort_keys=True,
        )


__all__ = ["MultiSearchTool", "default_router", "set_router"]
