"""End-to-end tests for the source router (registry + breaker + dedupe)."""
from __future__ import annotations

from polaris_mcp import SourceRegistry, SourceRouter, Work
from polaris_mcp.circuit_breaker import CircuitState


class _StaticServer:
    def __init__(self, kind: str, works: list[Work], *, raises: bool = False) -> None:
        self.kind = kind
        self._works = works
        self._raises = raises
        self.calls = 0

    def search(self, query: str, *, limit: int = 10) -> list[Work]:  # noqa: ARG002
        self.calls += 1
        if self._raises:
            raise RuntimeError("boom")
        return list(self._works[:limit])


def _w(canonical_id: str, *, doi: str = "", arxiv_id: str = "", source_kind: str = "arxiv") -> Work:
    return Work(
        canonical_id=canonical_id,
        title=canonical_id,
        doi=doi,
        arxiv_id=arxiv_id,
        source_kind=source_kind,
    )


def test_router_dedupes_by_canonical_id() -> None:
    arxiv_srv = _StaticServer(
        "arxiv",
        [_w("doi:10.1/x", doi="10.1/x"), _w("arxiv:2305.1", arxiv_id="2305.1")],
    )
    cross_srv = _StaticServer(
        "crossref",
        [_w("doi:10.1/x", doi="10.1/x", source_kind="crossref"),
         _w("doi:10.1/y", doi="10.1/y", source_kind="crossref")],
    )
    reg = SourceRegistry()
    reg.register(kind="arxiv", server=arxiv_srv, priority=10)
    reg.register(kind="crossref", server=cross_srv, priority=20)
    router = SourceRouter(reg)

    works, stats = router.search("x")
    canon_ids = [w.canonical_id for w in works]
    assert canon_ids == ["doi:10.1/x", "arxiv:2305.1", "doi:10.1/y"]
    assert stats.sources_called == 2
    assert stats.raw_results == 4
    assert stats.deduped_results == 3


def test_router_short_circuits_when_breaker_open() -> None:
    bad = _StaticServer("arxiv", [], raises=True)
    good = _StaticServer("crossref", [_w("doi:10.1/y", doi="10.1/y", source_kind="crossref")])
    reg = SourceRegistry()
    reg.register(kind="arxiv", server=bad, priority=10)
    reg.register(kind="crossref", server=good, priority=20)
    router = SourceRouter(reg)

    # Trip the bad server's breaker by exceeding the failure threshold.
    for _ in range(5):
        router.search("anything")
    arxiv_row = reg.get("arxiv")
    assert arxiv_row is not None
    assert arxiv_row.breaker.state is CircuitState.OPEN

    works, stats = router.search("anything-final")
    assert stats.sources_short_circuited == 1
    assert stats.sources_called == 1
    assert all(w.source_kind == "crossref" for w in works)


def test_router_kinds_filter_and_ordering() -> None:
    a = _StaticServer("arxiv", [_w("arxiv:1", arxiv_id="1")])
    b = _StaticServer("crossref", [_w("doi:1", doi="1", source_kind="crossref")])
    c = _StaticServer("openalex", [_w("openalex:W1", source_kind="openalex")])
    reg = SourceRegistry()
    reg.register(kind="arxiv", server=a, priority=10)
    reg.register(kind="crossref", server=b, priority=20)
    reg.register(kind="openalex", server=c, priority=30)
    router = SourceRouter(reg)

    works, stats = router.search("q", kinds=("openalex", "arxiv"))
    canon = [w.canonical_id for w in works]
    assert canon == ["openalex:W1", "arxiv:1"]
    assert "crossref" not in stats.per_source


def test_router_disabled_source_skipped() -> None:
    a = _StaticServer("arxiv", [_w("arxiv:1", arxiv_id="1")])
    reg = SourceRegistry()
    row = reg.register(kind="arxiv", server=a, priority=10)
    row.enabled = False
    router = SourceRouter(reg)

    works, stats = router.search("q")
    assert works == []
    assert stats.sources_called == 0
