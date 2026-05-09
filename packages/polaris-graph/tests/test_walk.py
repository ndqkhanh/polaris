"""Citation-walk tests — uses an in-memory backbone fake."""
from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from polaris_graph import WalkBudget, citation_walk
from polaris_mcp.schema import Work


@dataclass
class _FakeBackbone:
    works: dict[str, Work]
    refs: dict[str, list[str]] = field(default_factory=dict)
    citers: dict[str, list[str]] = field(default_factory=dict)

    def get_work(self, canonical_id: str):
        return self.works.get(canonical_id)

    def references(self, canonical_id: str, *, limit: int = 25):
        ids = self.refs.get(canonical_id, [])[:limit]
        return [self.works[c] for c in ids if c in self.works]

    def cited_by(self, canonical_id: str, *, limit: int = 25):
        ids = self.citers.get(canonical_id, [])[:limit]
        return [self.works[c] for c in ids if c in self.works]


def _w(cid: str, title: str = "") -> Work:
    return Work(canonical_id=cid, title=title or cid, source_kind="openalex")


def test_backward_walk_collects_references() -> None:
    works = {cid: _w(cid) for cid in ("openalex:A", "openalex:B", "openalex:C", "openalex:D")}
    bb = _FakeBackbone(
        works=works,
        refs={
            "openalex:A": ["openalex:B", "openalex:C"],
            "openalex:B": ["openalex:D"],
        },
    )
    result = citation_walk(bb, "openalex:A", direction="backward", budget=WalkBudget(max_works=10, max_hops=3))
    canon = {w.canonical_id for w in result.order()}
    assert {"openalex:A", "openalex:B", "openalex:C", "openalex:D"} <= canon
    assert ("openalex:A", "openalex:B") in result.edges
    assert ("openalex:B", "openalex:D") in result.edges
    assert not result.hit_budget


def test_walk_respects_max_hops() -> None:
    works = {cid: _w(cid) for cid in ("a", "b", "c")}
    bb = _FakeBackbone(works=works, refs={"a": ["b"], "b": ["c"]})
    result = citation_walk(bb, "a", direction="backward", budget=WalkBudget(max_works=10, max_hops=1))
    canon = {w.canonical_id for w in result.order()}
    assert canon == {"a", "b"}
    assert "c" not in canon


def test_walk_respects_max_works() -> None:
    works = {cid: _w(cid) for cid in "abcdef"}
    bb = _FakeBackbone(works=works, refs={"a": list("bcdef")})
    result = citation_walk(bb, "a", direction="backward", budget=WalkBudget(max_works=3, max_hops=2))
    assert len(result.works) == 3
    assert result.hit_budget


def test_forward_walk_uses_cited_by() -> None:
    works = {cid: _w(cid) for cid in ("a", "b", "c")}
    bb = _FakeBackbone(works=works, citers={"a": ["b"], "b": ["c"]})
    result = citation_walk(bb, "a", direction="forward", budget=WalkBudget(max_works=10, max_hops=2))
    canon = {w.canonical_id for w in result.order()}
    assert canon == {"a", "b", "c"}
    assert ("b", "a") in result.edges     # forward edges flipped (citer -> seed)
    assert ("c", "b") in result.edges


def test_walk_budget_bright_line_refuses() -> None:
    bb = _FakeBackbone(works={"a": _w("a")})
    with pytest.raises(ValueError, match="BL-GRAPH-WALK-LARGE"):
        citation_walk(bb, "a", budget=WalkBudget(max_works=10_000))


def test_walk_unknown_seed_returns_empty() -> None:
    bb = _FakeBackbone(works={})
    result = citation_walk(bb, "missing")
    assert result.order() == []
    assert not result.hit_budget
