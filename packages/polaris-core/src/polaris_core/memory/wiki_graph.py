"""Mind-map Wiki backbone — typed graph (v2.3 P34).

Co-STORM ([stanford-oval/storm](https://github.com/stanford-oval/storm))
treats the Wiki as a *dynamic mind-map*: typed nodes for claims,
sources, contradictions, questions, findings; typed edges for
supports / cites / contradicts / clarifies / derived_from. The graph
is the canonical state; flat-markdown is a render.

Storage layout (alongside the existing ``wiki/store.py``)::

    <program_dir>/wiki_graph/
      nodes.jsonl
      edges.jsonl

Both files are append-only JSONL. Tombstones are explicit
``_deleted=True`` rows.
"""
from __future__ import annotations

import enum
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any


_BRIGHT_LINE_LEAK: str = "BL-WIKI-GRAPH-LEAK"


class WikiNodeKind(str, enum.Enum):
    CLAIM = "claim"
    SOURCE = "source"
    CONTRADICTION = "contradiction"
    QUESTION = "question"
    FINDING = "finding"
    OUTLINE = "outline"


class WikiEdgeKind(str, enum.Enum):
    SUPPORTS = "supports"
    CITES = "cites"
    CONTRADICTS = "contradicts"
    CLARIFIES = "clarifies"
    DERIVED_FROM = "derived_from"
    UNDER = "under"                # outline parent → child


@dataclass(frozen=True)
class WikiNode:
    """One typed node."""

    node_id: str
    kind: WikiNodeKind
    text: str
    purpose: str = "research"        # "research" or "eval"; BL-WIKI-GRAPH-LEAK
    created_ts: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict, compare=False)

    def to_json(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "kind": self.kind.value,
            "text": self.text,
            "purpose": self.purpose,
            "created_ts": self.created_ts,
            "extra": dict(self.extra),
        }

    @classmethod
    def from_json(cls, row: dict[str, Any]) -> "WikiNode":
        return cls(
            node_id=str(row["node_id"]),
            kind=WikiNodeKind(row["kind"]),
            text=str(row["text"]),
            purpose=str(row.get("purpose", "research")),
            created_ts=float(row.get("created_ts", 0.0)),
            extra=dict(row.get("extra", {}) or {}),
        )


@dataclass(frozen=True)
class WikiEdge:
    """One typed edge."""

    src: str
    dst: str
    kind: WikiEdgeKind
    weight: float = 1.0
    created_ts: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict, compare=False)

    def to_json(self) -> dict[str, Any]:
        return {
            "src": self.src,
            "dst": self.dst,
            "kind": self.kind.value,
            "weight": self.weight,
            "created_ts": self.created_ts,
            "extra": dict(self.extra),
        }

    @classmethod
    def from_json(cls, row: dict[str, Any]) -> "WikiEdge":
        return cls(
            src=str(row["src"]),
            dst=str(row["dst"]),
            kind=WikiEdgeKind(row["kind"]),
            weight=float(row.get("weight", 1.0)),
            created_ts=float(row.get("created_ts", 0.0)),
            extra=dict(row.get("extra", {}) or {}),
        )


class EvalLeakError(RuntimeError):
    """Raised when an edge would link an eval-purpose node to research."""


class WikiGraph:
    """Filesystem-first typed mind-map graph."""

    def __init__(self, program_dir: Path | str) -> None:
        self._dir = Path(program_dir) / "wiki_graph"
        self._dir.mkdir(parents=True, exist_ok=True)
        self._nodes_path = self._dir / "nodes.jsonl"
        self._edges_path = self._dir / "edges.jsonl"
        self._lock = Lock()
        self._nodes: dict[str, WikiNode] = {}
        self._edges: list[WikiEdge] = []
        self._adjacency: dict[str, list[WikiEdge]] = {}
        self._load()

    @property
    def nodes_path(self) -> Path:
        return self._nodes_path

    @property
    def edges_path(self) -> Path:
        return self._edges_path

    def __len__(self) -> int:
        return len(self._nodes)

    def has_node(self, node_id: str) -> bool:
        return node_id in self._nodes

    def get_node(self, node_id: str) -> WikiNode:
        return self._nodes[node_id]

    def all_nodes(self) -> tuple[WikiNode, ...]:
        return tuple(self._nodes.values())

    def edges_from(self, node_id: str) -> tuple[WikiEdge, ...]:
        return tuple(self._adjacency.get(node_id, []))

    def all_edges(self) -> tuple[WikiEdge, ...]:
        return tuple(self._edges)

    def add_node(
        self,
        node_id: str,
        kind: WikiNodeKind,
        text: str,
        *,
        purpose: str = "research",
        extra: dict[str, Any] | None = None,
    ) -> WikiNode:
        if node_id in self._nodes:
            raise ValueError(f"WikiGraph: node {node_id!r} already exists")
        node = WikiNode(
            node_id=node_id,
            kind=kind,
            text=text,
            purpose=purpose,
            created_ts=time.time(),
            extra=dict(extra or {}),
        )
        with self._lock:
            self._nodes[node_id] = node
            with self._nodes_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(node.to_json(), sort_keys=True))
                fh.write("\n")
        return node

    def add_edge(
        self,
        src: str,
        dst: str,
        kind: WikiEdgeKind,
        *,
        weight: float = 1.0,
        extra: dict[str, Any] | None = None,
    ) -> WikiEdge:
        if src not in self._nodes:
            raise KeyError(f"WikiGraph: src {src!r} not in graph")
        if dst not in self._nodes:
            raise KeyError(f"WikiGraph: dst {dst!r} not in graph")
        # BL-WIKI-GRAPH-LEAK — eval-purpose nodes cannot edge to research-
        # purpose nodes (or vice versa). Same-purpose edges are admitted.
        src_purpose = self._nodes[src].purpose
        dst_purpose = self._nodes[dst].purpose
        if src_purpose != dst_purpose:
            raise EvalLeakError(
                f"{_BRIGHT_LINE_LEAK}: refusing edge {src!r} ({src_purpose}) "
                f"-> {dst!r} ({dst_purpose}); cross-purpose edges forbidden"
            )
        edge = WikiEdge(
            src=src, dst=dst, kind=kind, weight=weight,
            created_ts=time.time(), extra=dict(extra or {}),
        )
        with self._lock:
            self._edges.append(edge)
            self._adjacency.setdefault(src, []).append(edge)
            with self._edges_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(edge.to_json(), sort_keys=True))
                fh.write("\n")
        return edge

    def render_to_markdown(self) -> str:
        """Render the graph as a flat outline.

        Top-level: every OUTLINE node, sorted by creation time. Each
        outline node nests its UNDER children. Other nodes follow as
        a flat "Findings" section, ordered by kind.
        """
        outlines = sorted(
            (n for n in self._nodes.values() if n.kind is WikiNodeKind.OUTLINE),
            key=lambda n: n.created_ts,
        )
        lines: list[str] = []
        for outline in outlines:
            lines.append(f"# {outline.text}")
            children = [
                e for e in self._adjacency.get(outline.node_id, [])
                if e.kind is WikiEdgeKind.UNDER
            ]
            for edge in children:
                child = self._nodes.get(edge.dst)
                if child is None:
                    continue
                lines.append(f"- ({child.kind.value}) {child.text}")
            lines.append("")
        # Flat "Findings" section for non-outline nodes that aren't
        # already rendered under an outline.
        rendered_under: set[str] = set()
        for outline in outlines:
            for edge in self._adjacency.get(outline.node_id, []):
                if edge.kind is WikiEdgeKind.UNDER:
                    rendered_under.add(edge.dst)
        flat = [
            n for n in self._nodes.values()
            if n.kind is not WikiNodeKind.OUTLINE
            and n.node_id not in rendered_under
        ]
        if flat:
            lines.append("## Findings")
            for node in sorted(flat, key=lambda n: (n.kind.value, n.created_ts)):
                lines.append(f"- ({node.kind.value}) {node.text}")
        return "\n".join(lines).rstrip() + "\n"

    # --- internal -------------------------------------------------------

    def _load(self) -> None:
        if self._nodes_path.exists():
            with self._nodes_path.open("r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    node = WikiNode.from_json(json.loads(line))
                    self._nodes[node.node_id] = node
        if self._edges_path.exists():
            with self._edges_path.open("r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    edge = WikiEdge.from_json(json.loads(line))
                    self._edges.append(edge)
                    self._adjacency.setdefault(edge.src, []).append(edge)


__all__ = [
    "EvalLeakError",
    "WikiEdge",
    "WikiEdgeKind",
    "WikiGraph",
    "WikiNode",
    "WikiNodeKind",
]
