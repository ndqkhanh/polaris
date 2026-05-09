"""WikiGraph tests (v2.3 P34 — Co-STORM mind-map backbone)."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_core.memory.wiki_graph import (
    EvalLeakError,
    WikiEdgeKind,
    WikiGraph,
    WikiNodeKind,
)


def test_add_node_persists_and_loads(tmp_path: Path) -> None:
    g = WikiGraph(tmp_path)
    g.add_node("c1", WikiNodeKind.CLAIM, "claim text")
    g.add_node("s1", WikiNodeKind.SOURCE, "source text")
    fresh = WikiGraph(tmp_path)
    assert fresh.has_node("c1")
    assert fresh.get_node("c1").kind is WikiNodeKind.CLAIM


def test_add_node_duplicate_raises(tmp_path: Path) -> None:
    g = WikiGraph(tmp_path)
    g.add_node("c1", WikiNodeKind.CLAIM, "x")
    with pytest.raises(ValueError):
        g.add_node("c1", WikiNodeKind.CLAIM, "y")


def test_add_edge_persists_and_loads(tmp_path: Path) -> None:
    g = WikiGraph(tmp_path)
    g.add_node("c1", WikiNodeKind.CLAIM, "x")
    g.add_node("s1", WikiNodeKind.SOURCE, "y")
    g.add_edge("c1", "s1", WikiEdgeKind.CITES)
    fresh = WikiGraph(tmp_path)
    assert len(fresh.all_edges()) == 1
    edges = fresh.edges_from("c1")
    assert edges[0].kind is WikiEdgeKind.CITES


def test_add_edge_unknown_endpoint_raises(tmp_path: Path) -> None:
    g = WikiGraph(tmp_path)
    g.add_node("c1", WikiNodeKind.CLAIM, "x")
    with pytest.raises(KeyError):
        g.add_edge("c1", "missing", WikiEdgeKind.CITES)


def test_BL_WIKI_GRAPH_LEAK_blocks_cross_purpose_edge(tmp_path: Path) -> None:
    g = WikiGraph(tmp_path)
    g.add_node("research", WikiNodeKind.CLAIM, "x", purpose="research")
    g.add_node("eval", WikiNodeKind.CLAIM, "y", purpose="eval")
    with pytest.raises(EvalLeakError) as excinfo:
        g.add_edge("research", "eval", WikiEdgeKind.CITES)
    assert "BL-WIKI-GRAPH-LEAK" in str(excinfo.value)


def test_render_to_markdown_outline_layout(tmp_path: Path) -> None:
    g = WikiGraph(tmp_path)
    g.add_node("o1", WikiNodeKind.OUTLINE, "Background")
    g.add_node("c1", WikiNodeKind.CLAIM, "claim under outline")
    g.add_edge("o1", "c1", WikiEdgeKind.UNDER)
    g.add_node("f1", WikiNodeKind.FINDING, "orphan finding")
    md = g.render_to_markdown()
    assert "# Background" in md
    assert "- (claim) claim under outline" in md
    assert "## Findings" in md
    assert "- (finding) orphan finding" in md


def test_round_trip_50_nodes_100_edges(tmp_path: Path) -> None:
    g = WikiGraph(tmp_path)
    for i in range(50):
        g.add_node(f"n{i}", WikiNodeKind.CLAIM, f"text-{i}")
    for i in range(100):
        a = f"n{i % 50}"
        b = f"n{(i + 1) % 50}"
        if a == b:
            continue
        g.add_edge(a, b, WikiEdgeKind.SUPPORTS)
    fresh = WikiGraph(tmp_path)
    assert len(fresh.all_nodes()) == 50
    assert len(fresh.all_edges()) >= 90      # tolerate skip-on-self-loop
