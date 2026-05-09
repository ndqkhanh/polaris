"""arXiv source server — public Atom feed API, no key required.

Endpoint: ``http://export.arxiv.org/api/query?search_query=...``.

The arXiv API returns Atom XML with one ``<entry>`` per paper. We parse
with ``xml.etree.ElementTree`` (stdlib) — no extra dependency. The
server returns canonical :class:`Work` rows with ``arxiv_id`` set; the
canonical id has the form ``arxiv:<id>`` (or ``doi:<doi>`` if the entry
has a DOI).
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any

from ..schema import Work
from .http import HttpResponse, HttpTransport, UrllibTransport

_ATOM_NS = "{http://www.w3.org/2005/Atom}"
_ARXIV_NS = "{http://arxiv.org/schemas/atom}"

ARXIV_ENDPOINT = "http://export.arxiv.org/api/query"


class ArxivServer:
    """Concrete :class:`SourceServer` for arXiv."""

    kind = "arxiv"

    def __init__(self, *, transport: HttpTransport | None = None) -> None:
        self._http = transport or UrllibTransport()

    def search(self, query: str, *, limit: int = 10) -> list[Work]:
        if not query.strip():
            return []
        params = {
            "search_query": f"all:{query}",
            "start": "0",
            "max_results": str(min(max(limit, 1), 100)),
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
        resp = self._http.get(ARXIV_ENDPOINT, params=params, timeout=30.0)
        return self._parse(resp)

    def _parse(self, resp: HttpResponse) -> list[Work]:
        if resp.status != 200 or not resp.body:
            return []
        try:
            root = ET.fromstring(resp.body)
        except ET.ParseError:
            return []
        works: list[Work] = []
        for entry in root.findall(f"{_ATOM_NS}entry"):
            works.append(self._entry_to_work(entry))
        return works

    def _entry_to_work(self, entry: ET.Element) -> Work:
        def _t(tag: str) -> str:
            el = entry.find(tag)
            return (el.text or "").strip() if el is not None and el.text else ""

        title = _t(f"{_ATOM_NS}title")
        abstract = _t(f"{_ATOM_NS}summary")
        published = _t(f"{_ATOM_NS}published")
        year: int | None = None
        if published[:4].isdigit():
            year = int(published[:4])
        # arXiv id from the entry id URL — last path segment with version.
        id_url = _t(f"{_ATOM_NS}id")
        arxiv_id = ""
        if "/abs/" in id_url:
            arxiv_id = id_url.split("/abs/")[-1]
        # Optional DOI element.
        doi = ""
        doi_el = entry.find(f"{_ARXIV_NS}doi")
        if doi_el is not None and doi_el.text:
            doi = doi_el.text.strip()
        # Authors.
        authors: list[str] = []
        for a in entry.findall(f"{_ATOM_NS}author"):
            n = a.find(f"{_ATOM_NS}name")
            if n is not None and n.text:
                authors.append(n.text.strip())
        # Venue / journal-ref.
        venue = ""
        venue_el = entry.find(f"{_ARXIV_NS}journal_ref")
        if venue_el is not None and venue_el.text:
            venue = venue_el.text.strip()

        canonical = Work.derive_canonical_id(
            doi=doi,
            arxiv_id=arxiv_id,
            fallback=f"arxiv:{id_url or title[:32]}",
        )
        return Work(
            canonical_id=canonical,
            title=title,
            authors=tuple(authors),
            year=year,
            venue=venue,
            abstract=abstract,
            doi=doi,
            arxiv_id=arxiv_id,
            source_kind=self.kind,
            source_url=id_url,
            raw={"published": published},
        )


__all__: list[Any] = ["ArxivServer", "ARXIV_ENDPOINT"]
