"""Program Graph — block 03.

The unit of work is a *program* (multiple papers, ideas, experiments,
claims), not a single paper. The graph is the spine.
"""
from __future__ import annotations

from .edges import EdgeKind, GraphEdge
from .nodes import GraphNode, NodeKind
from .store import ProgramGraph

__all__ = [
    "EdgeKind",
    "GraphEdge",
    "GraphNode",
    "NodeKind",
    "ProgramGraph",
]
