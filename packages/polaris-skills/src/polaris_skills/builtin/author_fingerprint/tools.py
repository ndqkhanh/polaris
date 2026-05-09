"""Tools for the ``author-fingerprint`` skill (P27)."""
from __future__ import annotations

import json
from typing import Any

from polaris_core.tools import Tool, ToolError
from polaris_graph import build_author_fingerprint
from polaris_mcp.schema import Work


class AuthorFingerprintTool(Tool):
    """``author_fingerprint(name, works)`` — build a research portrait."""

    def __init__(self) -> None:
        super().__init__(
            name="author_fingerprint",
            description="Build a topic / venue / volume fingerprint for one author from their Works.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        name = arguments.get("name", "")
        works_arg = arguments.get("works", [])
        if not isinstance(name, str) or not name.strip():
            raise ToolError("author_fingerprint: 'name' must be a non-empty string")
        if not isinstance(works_arg, list):
            raise ToolError("author_fingerprint: 'works' must be a list of Work-shaped dicts")
        works = [
            Work(
                canonical_id=str(w.get("canonical_id", w.get("title", "?"))),
                title=str(w.get("title", "")),
                year=w.get("year") if isinstance(w.get("year"), int) else None,
                venue=str(w.get("venue", "")),
                abstract=str(w.get("abstract", "")),
            )
            for w in works_arg if isinstance(w, dict)
        ]
        fp = build_author_fingerprint(name, works, top_k=int(arguments.get("top_k", 30)))
        return json.dumps(
            {
                "name": fp.name,
                "topic_terms": list(fp.topic_terms),
                "venue_counts": [list(vc) for vc in fp.venue_counts],
                "output_volume": fp.output_volume,
                "earliest_year": fp.earliest_year,
                "latest_year": fp.latest_year,
            },
            sort_keys=True,
        )


__all__ = ["AuthorFingerprintTool"]
