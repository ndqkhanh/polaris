"""Citation-graph walks with a hard budget.

A walk is a breadth-first traversal of references (backward) or
cited-by (forward) edges over a :class:`GraphBackbone`. The walk
honours a :class:`WalkBudget` (max works, max hops); if the
``BL-GRAPH-WALK-LARGE`` cap fires the walk halts and surfaces what it
collected.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Literal

from polaris_mcp.schema import Work

from .backbone import GraphBackbone


@dataclass
class WalkBudget:
    max_works: int = 50
    max_hops: int = 3
    per_hop_limit: int = 25

    def cap_for_bright_line(self) -> bool:
        """Return True if this budget would trip BL-GRAPH-WALK-LARGE."""
        return self.max_works > 5000


@dataclass
class WalkResult:
    seed_id: str
    direction: Literal["forward", "backward"]
    works: dict[str, Work] = field(default_factory=dict)
    edges: list[tuple[str, str]] = field(default_factory=list)
    hops_visited: int = 0
    hit_budget: bool = False

    def order(self) -> list[Work]:
        """Return Works in the order they were discovered."""
        seen: list[Work] = []
        ids: list[str] = []
        for src, dst in self.edges:
            for cid in (src, dst):
                if cid in self.works and cid not in ids:
                    ids.append(cid)
                    seen.append(self.works[cid])
        # Include the seed if no edges were collected.
        if not seen and self.seed_id in self.works:
            seen.append(self.works[self.seed_id])
        return seen


def citation_walk(
    backbone: GraphBackbone,
    seed_id: str,
    *,
    direction: Literal["forward", "backward"] = "backward",
    budget: WalkBudget | None = None,
) -> WalkResult:
    """Walk the citation graph from ``seed_id`` in ``direction``.

    ``backward`` follows ``references`` edges (the seed cites these);
    ``forward`` follows ``cited_by`` edges (these cite the seed).
    """
    budget = budget or WalkBudget()
    if budget.cap_for_bright_line():
        raise ValueError(
            "citation_walk: WalkBudget.max_works > 5000 trips BL-GRAPH-WALK-LARGE; "
            "request HITL approval before raising the cap"
        )
    seed = backbone.get_work(seed_id)
    result = WalkResult(seed_id=seed_id, direction=direction)
    if seed is None:
        return result
    result.works[seed.canonical_id] = seed

    queue: deque[tuple[str, int]] = deque()
    queue.append((seed.canonical_id, 0))
    visited: set[str] = {seed.canonical_id}

    while queue:
        cid, hop = queue.popleft()
        if hop >= budget.max_hops:
            continue
        if direction == "backward":
            children = backbone.references(cid, limit=budget.per_hop_limit)
        else:
            children = backbone.cited_by(cid, limit=budget.per_hop_limit)
        result.hops_visited = max(result.hops_visited, hop + 1)
        for child in children:
            edge = (cid, child.canonical_id) if direction == "backward" else (child.canonical_id, cid)
            if child.canonical_id not in result.works:
                result.works[child.canonical_id] = child
            if edge not in result.edges:
                result.edges.append(edge)
            if len(result.works) >= budget.max_works:
                result.hit_budget = True
                return result
            if child.canonical_id not in visited:
                visited.add(child.canonical_id)
                queue.append((child.canonical_id, hop + 1))
    return result


__all__ = ["WalkBudget", "WalkResult", "citation_walk"]
