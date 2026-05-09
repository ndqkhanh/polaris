"""Tests for the Crossref source server using a FakeTransport."""
from __future__ import annotations

import json

from polaris_mcp.servers.crossref import CrossrefServer

from .conftest import FakeTransport


def _doc() -> bytes:
    return json.dumps(
        {
            "message": {
                "items": [
                    {
                        "DOI": "10.1145/abcdef",
                        "title": ["A paper title"],
                        "container-title": ["JACM"],
                        "issued": {"date-parts": [[2024, 5, 1]]},
                        "author": [
                            {"given": "Frida", "family": "Faraday"},
                            {"given": "George", "family": "Gauss"},
                        ],
                        "abstract": "<jats:p>Abstract body</jats:p>",
                        "URL": "https://doi.org/10.1145/abcdef",
                        "is-referenced-by-count": 7,
                    },
                ]
            }
        }
    ).encode()


def test_crossref_parses_items() -> None:
    fake = FakeTransport()
    fake.add("api.crossref.org/works", _doc())
    server = CrossrefServer(transport=fake)
    works = server.search("research agents")
    assert len(works) == 1
    w = works[0]
    assert w.doi == "10.1145/abcdef"
    assert w.title == "A paper title"
    assert w.venue == "JACM"
    assert w.year == 2024
    assert w.authors == ("Frida Faraday", "George Gauss")
    assert w.canonical_id.startswith("doi:")


def test_crossref_blank_query() -> None:
    server = CrossrefServer(transport=FakeTransport())
    assert server.search("") == []


def test_crossref_garbage_response() -> None:
    fake = FakeTransport()
    fake.add("api.crossref.org/works", b"{bad")
    server = CrossrefServer(transport=fake)
    assert server.search("anything") == []
