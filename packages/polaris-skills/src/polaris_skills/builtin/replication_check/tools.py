"""Tools for the ``replication-check`` skill (P24)."""
from __future__ import annotations

import json
from typing import Any

from polaris_core.tools import Tool, ToolError
from polaris_trust.replication import ReplicationTracker


class ReplicationCheckTool(Tool):
    """``replication_check(doi)`` — list known replications of a paper."""

    def __init__(self, tracker: ReplicationTracker | None = None) -> None:
        super().__init__(
            name="replication_check",
            description="List known replications of a paper by DOI.",
        )
        self._tracker = tracker or ReplicationTracker()

    def run(self, arguments: dict[str, Any]) -> str:
        doi = arguments.get("doi", "")
        if not isinstance(doi, str) or not doi.strip():
            raise ToolError("replication_check: 'doi' must be a non-empty string")
        links = self._tracker.replications_of(doi)
        return json.dumps(
            {
                "doi": doi,
                "replications": [
                    {"replicating_doi": link.replicating_doi, "outcome": link.outcome}
                    for link in links
                ],
            },
            sort_keys=True,
        )


__all__ = ["ReplicationCheckTool"]
