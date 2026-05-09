"""Shared test helpers."""
from __future__ import annotations

from dataclasses import dataclass, field

from polaris_mcp.servers.http import HttpResponse


@dataclass
class FakeTransport:
    responses: list[tuple[str, HttpResponse]] = field(default_factory=list)
    calls: list[tuple[str, dict[str, str] | None]] = field(default_factory=list)

    def add(self, url_substring: str, body: bytes, *, status: int = 200) -> None:
        self.responses.append(
            (url_substring, HttpResponse(status=status, body=body, headers={}))
        )

    def get(self, url, *, params=None, headers=None, timeout=30.0):  # noqa: ARG002
        self.calls.append((url, dict(params) if params else None))
        for needle, resp in self.responses:
            if needle in url:
                return resp
        return HttpResponse(status=599, body=b"", headers={})
