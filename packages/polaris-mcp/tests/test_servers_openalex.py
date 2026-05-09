"""Tests for the OpenAlex source server using a FakeTransport."""
from __future__ import annotations

import json

from polaris_mcp.servers.openalex import OpenAlexServer, _reconstruct_abstract

from .conftest import FakeTransport


def _doc() -> bytes:
    return json.dumps(
        {
            "results": [
                {
                    "id": "https://openalex.org/W123",
                    "doi": "https://doi.org/10.1111/abcd",
                    "title": "A paper about RAG",
                    "publication_year": 2025,
                    "host_venue": {"display_name": "EMNLP"},
                    "authorships": [
                        {"author": {"display_name": "D. Drake"}},
                        {"author": {"display_name": "E. Eden"}},
                    ],
                    "abstract_inverted_index": {
                        "Hello": [0],
                        "world": [1],
                        "of": [2],
                        "RAG": [3],
                    },
                    "cited_by_count": 42,
                },
                {
                    "id": "https://openalex.org/W456",
                    "doi": "",
                    "title": "Untitled but with id",
                    "publication_year": None,
                    "host_venue": None,
                    "authorships": [],
                    "abstract_inverted_index": None,
                },
            ]
        }
    ).encode()


def test_openalex_parses_results() -> None:
    fake = FakeTransport()
    fake.add("api.openalex.org/works", _doc())
    server = OpenAlexServer(transport=fake, mailto="ci@example.org")
    works = server.search("retrieval augmented generation", limit=5)
    assert len(works) == 2
    first = works[0]
    assert first.title == "A paper about RAG"
    assert first.doi == "10.1111/abcd"
    assert first.year == 2025
    assert first.venue == "EMNLP"
    assert first.authors == ("D. Drake", "E. Eden")
    assert first.abstract == "Hello world of RAG"
    assert first.canonical_id.startswith("doi:")
    second = works[1]
    assert second.canonical_id.startswith("openalex:")


def test_openalex_propagates_mailto_for_polite_pool() -> None:
    fake = FakeTransport()
    fake.add("api.openalex.org/works", b'{"results": []}')
    server = OpenAlexServer(transport=fake, mailto="ci@example.org")
    server.search("anything")
    _, params = fake.calls[-1]
    assert params is not None
    assert params.get("mailto") == "ci@example.org"


def test_reconstruct_abstract_handles_empty() -> None:
    assert _reconstruct_abstract({}) == ""
    assert _reconstruct_abstract({"x": "not a list"}) == ""


def test_openalex_handles_garbage_json() -> None:
    fake = FakeTransport()
    fake.add("api.openalex.org/works", b"{not json")
    server = OpenAlexServer(transport=fake)
    assert server.search("anything") == []
