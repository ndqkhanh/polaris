"""Tiny HTTP transport abstraction so source servers are testable.

The default transport uses ``urllib.request`` from the Python standard
library — no extra dependencies. Tests inject a fake transport that
returns recorded fixtures.
"""
from __future__ import annotations

import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class HttpResponse:
    status: int
    body: bytes
    headers: dict[str, str]

    def text(self, encoding: str = "utf-8", errors: str = "replace") -> str:
        return self.body.decode(encoding, errors=errors)


class HttpTransport(Protocol):
    """Minimal sync HTTP GET transport. Tests substitute their own."""

    def get(
        self,
        url: str,
        *,
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
        timeout: float = 30.0,
    ) -> HttpResponse: ...


class UrllibTransport:
    """Default transport — stdlib only, no third-party dependency."""

    def __init__(self, *, default_user_agent: str = "polaris-mcp/0.2.0") -> None:
        self._ua = default_user_agent

    def get(
        self,
        url: str,
        *,
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
        timeout: float = 30.0,
    ) -> HttpResponse:
        if params:
            sep = "&" if "?" in url else "?"
            url = url + sep + urllib.parse.urlencode(params, doseq=True)
        req = urllib.request.Request(url)  # noqa: S310 — http(s) only by callers
        req.add_header("User-Agent", self._ua)
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
                body = resp.read()
                hdrs = {k.lower(): v for k, v in resp.headers.items()}
                return HttpResponse(status=resp.status, body=body, headers=hdrs)
        except urllib.error.HTTPError as e:
            body = e.read() if hasattr(e, "read") else b""
            hdrs = {k.lower(): v for k, v in e.headers.items()} if e.headers else {}
            return HttpResponse(status=e.code, body=body, headers=hdrs)


__all__ = ["HttpResponse", "HttpTransport", "UrllibTransport"]
