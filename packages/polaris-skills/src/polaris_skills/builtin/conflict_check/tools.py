"""Tools for the ``conflict-check`` skill (P27)."""
from __future__ import annotations

import json
from typing import Any

from polaris_core.tools import Tool, ToolError
from polaris_graph import FundingRegistry


class ConflictCheckTool(Tool):
    """``conflict_check(author_funders_by_doi, cited_dois)`` — list COI signals."""

    def __init__(self, registry: FundingRegistry | None = None) -> None:
        super().__init__(
            name="conflict_check",
            description="Surface shared-funder conflicts of interest between an author's history and cited works.",
        )
        self._registry = registry

    def run(self, arguments: dict[str, Any]) -> str:
        if self._registry is None:
            raise ToolError("conflict_check: no FundingRegistry configured")
        afbd = arguments.get("author_funders_by_doi", {})
        cited = arguments.get("cited_dois", [])
        if not isinstance(afbd, dict):
            raise ToolError("conflict_check: 'author_funders_by_doi' must be a dict")
        if not isinstance(cited, list):
            raise ToolError("conflict_check: 'cited_dois' must be a list")
        coi = self._registry.conflicts(
            author_funders_by_doi={str(k): list(v) for k, v in afbd.items() if isinstance(v, list)},
            cited_dois=[str(d) for d in cited],
        )
        return json.dumps({"conflicts": [list(c) for c in coi]}, sort_keys=True)


__all__ = ["ConflictCheckTool"]
