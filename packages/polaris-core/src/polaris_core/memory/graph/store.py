"""Filesystem-first Program Graph store.

Layout under ``<program_dir>/graph/``:

    nodes.jsonl   — one JSON row per node, append-on-update
    edges.jsonl   — one JSON row per edge, append-only

Reads load the entire file into memory (programs of 10k nodes are still
sub-megabyte), then in-memory indices serve neighbour queries. Writes go
to disk synchronously so a crash mid-loop loses at most the last write.

Node updates are *append* events — the latest row for a given id wins.
This gives us a free audit trail. Compaction (snapshot + truncate) is
left to a later operations sub-phase.
"""
from __future__ import annotations

import json
import time
from collections.abc import Iterable
from pathlib import Path
from threading import Lock

from .edges import EdgeKind, GraphEdge
from .nodes import GraphNode, NodeKind


class ProgramGraph:
    """In-memory graph backed by two append-only JSONL files."""

    def __init__(self, program_dir: Path | str) -> None:
        self._dir = Path(program_dir) / "graph"
        self._dir.mkdir(parents=True, exist_ok=True)
        self._nodes_path = self._dir / "nodes.jsonl"
        self._edges_path = self._dir / "edges.jsonl"
        self._nodes: dict[str, GraphNode] = {}
        self._edges: list[GraphEdge] = []
        self._lock = Lock()
        self._load()

    @property
    def nodes_path(self) -> Path:
        return self._nodes_path

    @property
    def edges_path(self) -> Path:
        return self._edges_path

    # --- write API ------------------------------------------------------

    def add_node(
        self,
        node_id: str,
        kind: NodeKind,
        title: str = "",
        data: dict | None = None,
    ) -> GraphNode:
        now = time.time()
        node = GraphNode(
            id=node_id,
            kind=kind,
            title=title,
            data=dict(data or {}),
            created_ts=now,
            updated_ts=now,
        )
        return self._upsert(node, is_update=False)

    def update_node(
        self,
        node_id: str,
        *,
        title: str | None = None,
        data: dict | None = None,
    ) -> GraphNode:
        if node_id not in self._nodes:
            raise KeyError(f"unknown node {node_id!r}")
        prev = self._nodes[node_id]
        merged_data = dict(prev.data)
        if data:
            merged_data.update(data)
        node = GraphNode(
            id=prev.id,
            kind=prev.kind,
            title=title if title is not None else prev.title,
            data=merged_data,
            created_ts=prev.created_ts,
            updated_ts=time.time(),
        )
        return self._upsert(node, is_update=True)

    def add_edge(
        self,
        src: str,
        dst: str,
        kind: EdgeKind,
        data: dict | None = None,
    ) -> GraphEdge:
        if src not in self._nodes:
            raise KeyError(f"edge src {src!r} is not a known node")
        if dst not in self._nodes:
            raise KeyError(f"edge dst {dst!r} is not a known node")
        edge = GraphEdge(
            src=src,
            dst=dst,
            kind=kind,
            data=dict(data or {}),
            created_ts=time.time(),
        )
        with self._lock:
            self._edges.append(edge)
            with self._edges_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(edge.to_json(), sort_keys=True))
                f.write("\n")
        return edge

    # --- read API -------------------------------------------------------

    def get(self, node_id: str) -> GraphNode:
        return self._nodes[node_id]

    def has(self, node_id: str) -> bool:
        return node_id in self._nodes

    def __contains__(self, node_id: str) -> bool:
        return node_id in self._nodes

    def __len__(self) -> int:
        return len(self._nodes)

    def all_nodes(self) -> tuple[GraphNode, ...]:
        return tuple(self._nodes.values())

    def all_edges(self) -> tuple[GraphEdge, ...]:
        return tuple(self._edges)

    def nodes_of_kind(self, kind: NodeKind) -> tuple[GraphNode, ...]:
        return tuple(n for n in self._nodes.values() if n.kind is kind)

    def neighbours(
        self,
        node_id: str,
        *,
        direction: str = "out",
        kind: EdgeKind | None = None,
    ) -> tuple[GraphNode, ...]:
        """Return neighbour nodes of ``node_id``.

        ``direction``: ``"out"`` (src=node_id), ``"in"`` (dst=node_id),
        or ``"both"``.
        """
        if direction not in ("out", "in", "both"):
            raise ValueError(f"unknown direction {direction!r}")
        out: list[GraphNode] = []
        for e in self._edges:
            if kind is not None and e.kind is not kind:
                continue
            if direction in ("out", "both") and e.src == node_id:
                out.append(self._nodes[e.dst])
            if direction in ("in", "both") and e.dst == node_id:
                out.append(self._nodes[e.src])
        return tuple(out)

    # --- internal -------------------------------------------------------

    def _upsert(self, node: GraphNode, *, is_update: bool) -> GraphNode:
        with self._lock:
            self._nodes[node.id] = node
            with self._nodes_path.open("a", encoding="utf-8") as f:
                row = node.to_json()
                row["_op"] = "update" if is_update else "create"
                f.write(json.dumps(row, sort_keys=True))
                f.write("\n")
        return node

    def _load(self) -> None:
        if self._nodes_path.exists():
            for row in self._read_jsonl(self._nodes_path):
                row.pop("_op", None)
                node = GraphNode.from_json(row)
                self._nodes[node.id] = node   # latest wins
        if self._edges_path.exists():
            for row in self._read_jsonl(self._edges_path):
                self._edges.append(GraphEdge.from_json(row))

    @staticmethod
    def _read_jsonl(path: Path) -> Iterable[dict]:
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                yield json.loads(line)


__all__ = ["ProgramGraph"]
