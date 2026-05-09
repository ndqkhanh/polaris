"""Tools for the ``lit-graph-walk`` skill (P22)."""
from __future__ import annotations

import json
from typing import Any

from polaris_core.tools import Tool, ToolError
from polaris_graph import OpenAlexBackbone, WalkBudget, citation_walk
from polaris_graph.backbone import GraphBackbone


class GraphWalkTool(Tool):
    """``graph_walk(seed, direction?, max_works?, max_hops?)``."""

    def __init__(self, backbone: GraphBackbone | None = None) -> None:
        super().__init__(
            name="graph_walk",
            description="Walk the citation graph from a seed paper using OpenAlex.",
        )
        self._backbone = backbone or OpenAlexBackbone()

    def run(self, arguments: dict[str, Any]) -> str:
        seed = arguments.get("seed", "")
        if not isinstance(seed, str) or not seed.strip():
            raise ToolError("graph_walk: 'seed' must be a non-empty canonical id")
        direction = arguments.get("direction", "backward")
        if direction not in ("backward", "forward"):
            raise ToolError("graph_walk: 'direction' must be 'backward' or 'forward'")
        try:
            max_works = int(arguments.get("max_works", 50))
            max_hops = int(arguments.get("max_hops", 3))
        except (TypeError, ValueError) as exc:
            raise ToolError("graph_walk: 'max_works' and 'max_hops' must be ints") from exc
        budget = WalkBudget(max_works=max(1, max_works), max_hops=max(1, max_hops))
        result = citation_walk(self._backbone, seed, direction=direction, budget=budget)
        return json.dumps(
            {
                "seed_id": result.seed_id,
                "direction": result.direction,
                "works": [w.to_json() for w in result.order()],
                "edges": list(result.edges),
                "hops_visited": result.hops_visited,
                "hit_budget": result.hit_budget,
            },
            ensure_ascii=False,
            sort_keys=True,
        )


__all__ = ["GraphWalkTool"]
