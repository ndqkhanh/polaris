"""Test fixtures and helpers for polaris-mcp tests.

We never hit the live network in CI. Each source server accepts an
injectable :class:`HttpTransport`; tests pass a :class:`FakeTransport`
that returns canned responses keyed by URL substring.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from polaris_mcp.servers.http import HttpResponse


@dataclass
class FakeTransport:
    """Minimal HttpTransport for hermetic tests.

    ``responses`` maps a substring of the request URL to either a
    canned :class:`HttpResponse` or a callable taking the URL and
    returning one. The first substring that matches wins.
    """

    responses: list[tuple[str, HttpResponse]] = field(default_factory=list)
    calls: list[tuple[str, dict[str, str] | None]] = field(default_factory=list)

    def add(self, url_substring: str, body: bytes, *, status: int = 200,
            content_type: str = "application/json") -> None:
        self.responses.append(
            (
                url_substring,
                HttpResponse(status=status, body=body, headers={"content-type": content_type}),
            )
        )

    def get(self, url, *, params=None, headers=None, timeout=30.0):  # noqa: ARG002
        self.calls.append((url, dict(params) if params else None))
        for needle, resp in self.responses:
            if needle in url:
                return resp
        return HttpResponse(status=599, body=b"", headers={})
