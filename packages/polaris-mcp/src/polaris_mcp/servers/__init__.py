"""Built-in source servers shipping with v0.2.0 (P21).

Three sources, all free, all without API keys required:

- :mod:`polaris_mcp.servers.arxiv` — arXiv preprint server.
- :mod:`polaris_mcp.servers.openalex` — OpenAlex 250M-work scholarly graph.
- :mod:`polaris_mcp.servers.crossref` — Crossref REST (DOI metadata).

Every server accepts an injectable :class:`HttpTransport` so tests can
return canned responses without touching the network. The default
:class:`UrllibTransport` uses :mod:`urllib.request` from stdlib — no
extra dependency.
"""
from __future__ import annotations

from .arxiv import ArxivServer
from .crossref import CrossrefServer
from .http import HttpResponse, HttpTransport, UrllibTransport
from .openalex import OpenAlexServer

__all__ = [
    "ArxivServer",
    "CrossrefServer",
    "HttpResponse",
    "HttpTransport",
    "OpenAlexServer",
    "UrllibTransport",
]
