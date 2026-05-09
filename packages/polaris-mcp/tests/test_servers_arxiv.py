"""Tests for the arXiv source server using a FakeTransport."""
from __future__ import annotations

from polaris_mcp.servers.arxiv import ArxivServer

from .conftest import FakeTransport

ARXIV_SAMPLE = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"
      xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2306.01234v2</id>
    <title>Cross-model adversarial review for research agents</title>
    <summary>We study self-play blind spots and propose using a different model family.</summary>
    <published>2026-04-01T00:00:00Z</published>
    <author><name>Alice Adams</name></author>
    <author><name>Bob Brown</name></author>
    <arxiv:doi>10.48550/arXiv.2306.01234</arxiv:doi>
    <arxiv:journal_ref>NeurIPS 2026</arxiv:journal_ref>
  </entry>
  <entry>
    <id>http://arxiv.org/abs/2305.99999v1</id>
    <title>An unrelated paper</title>
    <summary>Tangential.</summary>
    <published>2025-12-12T00:00:00Z</published>
    <author><name>Carol Cao</name></author>
  </entry>
</feed>
"""


def _server() -> tuple[ArxivServer, FakeTransport]:
    fake = FakeTransport()
    fake.add("export.arxiv.org/api/query", ARXIV_SAMPLE, content_type="application/atom+xml")
    return ArxivServer(transport=fake), fake


def test_arxiv_search_parses_entries() -> None:
    server, _ = _server()
    works = server.search("cross-model adversarial", limit=10)
    assert len(works) == 2
    first = works[0]
    assert "Cross-model" in first.title
    assert first.arxiv_id == "2306.01234v2"
    assert first.doi.startswith("10.48550/arXiv.")
    assert first.year == 2026
    assert "Alice Adams" in first.authors
    # Canonical id prefers the DOI.
    assert first.canonical_id.startswith("doi:")
    assert first.source_kind == "arxiv"


def test_arxiv_returns_empty_on_blank_query() -> None:
    server, fake = _server()
    assert server.search("   ") == []
    assert fake.calls == []   # no HTTP call made


def test_arxiv_returns_empty_on_non_200() -> None:
    fake = FakeTransport()
    fake.add("export.arxiv.org", b"oops", status=503)
    server = ArxivServer(transport=fake)
    assert server.search("anything") == []


def test_arxiv_handles_garbage_xml() -> None:
    fake = FakeTransport()
    fake.add("export.arxiv.org", b"<<not-xml>>")
    server = ArxivServer(transport=fake)
    assert server.search("anything") == []
