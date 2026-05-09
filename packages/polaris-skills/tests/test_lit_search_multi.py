"""Tests for the lit-search-multi skill (P21)."""
from __future__ import annotations

import json

from polaris_mcp import SourceRegistry, SourceRouter, Work
from polaris_skills.builtin.lit_search_multi import MultiSearchTool


class _StaticServer:
    def __init__(self, kind: str, works: list[Work]) -> None:
        self.kind = kind
        self._works = works

    def search(self, query: str, *, limit: int = 10):  # noqa: ARG002
        return list(self._works[:limit])


def _router_with_two_sources() -> SourceRouter:
    a = _StaticServer(
        "arxiv",
        [
            Work(canonical_id="doi:10.1/x", title="alpha", doi="10.1/x", source_kind="arxiv"),
            Work(canonical_id="arxiv:2305.1", title="beta", arxiv_id="2305.1", source_kind="arxiv"),
        ],
    )
    b = _StaticServer(
        "crossref",
        [
            Work(canonical_id="doi:10.1/x", title="alpha", doi="10.1/x", source_kind="crossref"),
            Work(canonical_id="doi:10.1/y", title="gamma", doi="10.1/y", source_kind="crossref"),
        ],
    )
    reg = SourceRegistry()
    reg.register(kind="arxiv", server=a, priority=10)
    reg.register(kind="crossref", server=b, priority=20)
    return SourceRouter(reg)


def test_tool_returns_deduped_json() -> None:
    tool = MultiSearchTool(router=_router_with_two_sources())
    out = tool.run({"query": "research agents", "limit": 10})
    doc = json.loads(out)
    titles = [r["title"] for r in doc["results"]]
    assert titles == ["alpha", "beta", "gamma"]
    assert doc["stats"]["sources_called"] == 2
    assert doc["stats"]["raw_results"] == 4
    assert doc["stats"]["deduped_results"] == 3


def test_tool_rejects_blank_query() -> None:
    tool = MultiSearchTool(router=_router_with_two_sources())
    try:
        tool.run({"query": "  "})
    except Exception as exc:
        assert "query" in str(exc).lower()
    else:
        raise AssertionError("expected ToolError on blank query")


def test_tool_kinds_filter() -> None:
    tool = MultiSearchTool(router=_router_with_two_sources())
    out = tool.run({"query": "x", "kinds": ["crossref"]})
    doc = json.loads(out)
    assert {r["source_kind"] for r in doc["results"]} == {"crossref"}
