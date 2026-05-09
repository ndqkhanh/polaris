"""P26 — router honours domain-supplied source priority order."""
from __future__ import annotations

from polaris_domains import default_registry
from polaris_mcp import SourceRegistry, SourceRouter, Work


class _FakeSrv:
    def __init__(self, kind, works):
        self.kind = kind
        self._works = works

    def search(self, query, *, limit=10):  # noqa: ARG002
        return list(self._works)


def _w(cid, kind):
    return Work(canonical_id=cid, title=cid, source_kind=kind)


def test_router_honours_ml_shell_priority() -> None:
    reg = SourceRegistry()
    reg.register(kind="arxiv", server=_FakeSrv("arxiv", [_w("arxiv:1", "arxiv")]), priority=10)
    reg.register(kind="openalex", server=_FakeSrv("openalex", [_w("openalex:1", "openalex")]), priority=20)
    reg.register(kind="crossref", server=_FakeSrv("crossref", [_w("crossref:1", "crossref")]), priority=30)
    router = SourceRouter(reg)

    ml = default_registry().get("ml")
    works, _stats = router.search("q", kinds=ml.source_priority)
    sources = [w.source_kind for w in works]
    # Even though the registry priority would put arxiv first, the ML
    # shell prefers openalex.
    assert sources[0] == "openalex"
    assert "arxiv" in sources


def test_router_honours_biomed_shell_priority() -> None:
    reg = SourceRegistry()
    reg.register(kind="arxiv", server=_FakeSrv("arxiv", [_w("arxiv:1", "arxiv")]), priority=10)
    reg.register(kind="openalex", server=_FakeSrv("openalex", [_w("openalex:1", "openalex")]), priority=20)
    reg.register(kind="pubmed", server=_FakeSrv("pubmed", [_w("pubmed:1", "pubmed")]), priority=30)
    router = SourceRouter(reg)

    biomed = default_registry().get("biomed")
    works, _ = router.search("rct", kinds=biomed.source_priority)
    assert works[0].source_kind == "pubmed"
