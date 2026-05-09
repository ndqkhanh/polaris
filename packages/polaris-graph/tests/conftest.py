"""Test helpers shared across polaris_graph tests."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from polaris_mcp.servers.http import HttpResponse


@dataclass
class FakeTransport:
    responses: list[tuple[str, HttpResponse]] = field(default_factory=list)
    calls: list[tuple[str, dict[str, str] | None]] = field(default_factory=list)

    def add_json(self, url_substring: str, doc: dict, *, status: int = 200) -> None:
        body = json.dumps(doc).encode("utf-8")
        self.responses.append(
            (url_substring, HttpResponse(status=status, body=body, headers={}))
        )

    def get(self, url, *, params=None, headers=None, timeout=30.0):  # noqa: ARG002
        self.calls.append((url, dict(params) if params else None))
        for needle, resp in self.responses:
            if needle in url:
                return resp
        return HttpResponse(status=599, body=b"", headers={})
