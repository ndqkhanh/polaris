"""Phase 1b: Program Graph tests."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from polaris_core.memory import EdgeKind, NodeKind, ProgramGraph


def test_graph_starts_empty(tmp_path: Path) -> None:
    g = ProgramGraph(tmp_path)
    assert len(g) == 0
    assert g.all_nodes() == ()
    assert g.all_edges() == ()


def test_add_node_persists_and_indexes(tmp_path: Path) -> None:
    g = ProgramGraph(tmp_path)
    n = g.add_node("p1", NodeKind.PROGRAM, title="my program", data={"goal": "x"})
    assert n.id == "p1"
    assert n.kind is NodeKind.PROGRAM
    assert g.has("p1")
    assert "p1" in g
    assert len(g) == 1
    assert g.get("p1").title == "my program"
    assert g.nodes_path.exists()
    rows = [json.loads(line) for line in g.nodes_path.read_text().splitlines()]
    assert rows[0]["id"] == "p1"
    assert rows[0]["_op"] == "create"


def test_update_node_appends_update_row_and_merges_data(tmp_path: Path) -> None:
    g = ProgramGraph(tmp_path)
    g.add_node("p1", NodeKind.PROGRAM, title="orig", data={"goal": "x"})
    g.update_node("p1", title="renamed", data={"status": "active"})
    n = g.get("p1")
    assert n.title == "renamed"
    assert n.data == {"goal": "x", "status": "active"}
    rows = [json.loads(line) for line in g.nodes_path.read_text().splitlines()]
    assert rows[-1]["_op"] == "update"


def test_update_node_unknown_raises(tmp_path: Path) -> None:
    g = ProgramGraph(tmp_path)
    with pytest.raises(KeyError):
        g.update_node("nope", title="x")


def test_add_edge_requires_known_endpoints(tmp_path: Path) -> None:
    g = ProgramGraph(tmp_path)
    g.add_node("a", NodeKind.PAPER)
    with pytest.raises(KeyError) as exc:
        g.add_edge("a", "b", EdgeKind.CITES)
    assert "dst" in str(exc.value)


def test_add_edge_persists_and_neighbours_query(tmp_path: Path) -> None:
    g = ProgramGraph(tmp_path)
    g.add_node("paper-a", NodeKind.PAPER, title="A")
    g.add_node("paper-b", NodeKind.PAPER, title="B")
    g.add_node("paper-c", NodeKind.PAPER, title="C")
    g.add_edge("paper-a", "paper-b", EdgeKind.CITES)
    g.add_edge("paper-a", "paper-c", EdgeKind.EXTENDS)
    g.add_edge("paper-c", "paper-a", EdgeKind.CITES)

    out_neighbours = g.neighbours("paper-a", direction="out")
    assert {n.id for n in out_neighbours} == {"paper-b", "paper-c"}

    in_neighbours = g.neighbours("paper-a", direction="in")
    assert {n.id for n in in_neighbours} == {"paper-c"}

    both = g.neighbours("paper-a", direction="both")
    assert len(both) == 3   # b, c, c (c appears twice — out and in)

    extends_only = g.neighbours("paper-a", direction="out", kind=EdgeKind.EXTENDS)
    assert {n.id for n in extends_only} == {"paper-c"}


def test_neighbours_unknown_direction_raises(tmp_path: Path) -> None:
    g = ProgramGraph(tmp_path)
    g.add_node("a", NodeKind.PAPER)
    with pytest.raises(ValueError):
        g.neighbours("a", direction="sideways")


def test_graph_replays_from_disk(tmp_path: Path) -> None:
    g1 = ProgramGraph(tmp_path)
    g1.add_node("p1", NodeKind.PROGRAM, title="prog")
    g1.add_node("q1", NodeKind.QUESTION, title="why?")
    g1.add_edge("p1", "q1", EdgeKind.MOTIVATES)
    g1.update_node("q1", title="why is it slow?")

    g2 = ProgramGraph(tmp_path)
    assert len(g2) == 2
    assert g2.get("q1").title == "why is it slow?"
    assert len(g2.all_edges()) == 1
    assert g2.all_edges()[0].kind is EdgeKind.MOTIVATES


def test_nodes_of_kind_filter(tmp_path: Path) -> None:
    g = ProgramGraph(tmp_path)
    g.add_node("p1", NodeKind.PROGRAM)
    g.add_node("paper-a", NodeKind.PAPER)
    g.add_node("paper-b", NodeKind.PAPER)
    g.add_node("idea-1", NodeKind.IDEA)
    papers = g.nodes_of_kind(NodeKind.PAPER)
    assert {n.id for n in papers} == {"paper-a", "paper-b"}
