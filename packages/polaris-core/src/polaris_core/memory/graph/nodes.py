"""Typed nodes for the Program Graph.

Adding a new node kind is backward-compatible. Renaming or removing one
breaks downstream readers (provenance ledger, sponsor reports, eval
harness), so node kinds are stable strings.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any


class NodeKind(str, enum.Enum):
    """Node taxonomy for the program graph."""

    PROGRAM = "program"           # the umbrella research program
    QUESTION = "question"         # a single open research question
    PAPER = "paper"               # a published or preprint paper read by Polaris
    IDEA = "idea"                 # a candidate hypothesis Polaris proposed
    EXPERIMENT = "experiment"     # a planned or run experiment
    RESULT = "result"             # a numeric or artifact result
    CLAIM = "claim"               # a verifiable assertion Polaris makes
    ARTIFACT = "artifact"         # a non-textual output (model weights, dataset)
    TASK = "task"                 # a unit of work in the backlog


@dataclass(frozen=True)
class GraphNode:
    """One node in the program graph.

    ``id`` is globally unique per program (ULID-ish or caller-supplied).
    ``data`` carries kind-specific payload (e.g. paper.doi, claim.text,
    experiment.hypothesis_id). Schemas for each kind live in domain
    shells; the core only enforces the envelope.
    """

    id: str
    kind: NodeKind
    title: str = ""
    data: dict[str, Any] = field(default_factory=dict)
    created_ts: float = 0.0
    updated_ts: float = 0.0

    def to_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind.value,
            "title": self.title,
            "data": dict(self.data),
            "created_ts": self.created_ts,
            "updated_ts": self.updated_ts,
        }

    @classmethod
    def from_json(cls, row: dict[str, Any]) -> GraphNode:
        return cls(
            id=row["id"],
            kind=NodeKind(row["kind"]),
            title=row.get("title", ""),
            data=dict(row.get("data", {})),
            created_ts=float(row.get("created_ts", 0.0)),
            updated_ts=float(row.get("updated_ts", 0.0)),
        )


__all__ = ["GraphNode", "NodeKind"]
