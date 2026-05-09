"""Smoke tests — package imports cleanly and exposes P22 surface."""
from __future__ import annotations

from polaris_graph import (
    AuthorFingerprint,
    GraphBackbone,
    OpenAlexBackbone,
    WalkBudget,
    citation_walk,
)


def test_polaris_graph_imports() -> None:
    import polaris_graph

    assert polaris_graph.__version__ == "0.2.0"


def test_walk_budget_bright_line_check() -> None:
    assert not WalkBudget(max_works=50).cap_for_bright_line()
    assert WalkBudget(max_works=10_000).cap_for_bright_line()


def test_surface_types_exist() -> None:
    assert GraphBackbone is not None
    assert OpenAlexBackbone is not None
    assert AuthorFingerprint is not None
    assert citation_walk is not None
