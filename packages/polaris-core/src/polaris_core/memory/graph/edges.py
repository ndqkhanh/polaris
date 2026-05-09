"""Typed edges for the Program Graph.

Edges are directional. The semantics are read as ``src <kind> dst``:

- ``EXTENDS``      a paper extends another paper
- ``CONTRADICTS``  a result contradicts a claim
- ``SUPPORTS``     evidence supports a claim
- ``MOTIVATES``    a question motivates an idea
- ``IMPLEMENTS``   an experiment implements an idea
- ``PRODUCES``     an experiment produces a result / artifact
- ``DEPENDS_ON``   a task depends on another task

Adding new kinds is backward-compatible.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any


class EdgeKind(str, enum.Enum):
    """Edge taxonomy for the program graph."""

    EXTENDS = "extends"
    CONTRADICTS = "contradicts"
    SUPPORTS = "supports"
    REFUTES = "refutes"
    MOTIVATES = "motivates"
    IMPLEMENTS = "implements"
    PRODUCES = "produces"
    DEPENDS_ON = "depends_on"
    CITES = "cites"
    DERIVES_FROM = "derives_from"


@dataclass(frozen=True)
class GraphEdge:
    """One directed edge: ``src <kind> dst``."""

    src: str
    dst: str
    kind: EdgeKind
    data: dict[str, Any] = field(default_factory=dict)
    created_ts: float = 0.0

    def to_json(self) -> dict[str, Any]:
        return {
            "src": self.src,
            "dst": self.dst,
            "kind": self.kind.value,
            "data": dict(self.data),
            "created_ts": self.created_ts,
        }

    @classmethod
    def from_json(cls, row: dict[str, Any]) -> GraphEdge:
        return cls(
            src=row["src"],
            dst=row["dst"],
            kind=EdgeKind(row["kind"]),
            data=dict(row.get("data", {})),
            created_ts=float(row.get("created_ts", 0.0)),
        )


__all__ = ["EdgeKind", "GraphEdge"]
