"""OpenAlex source server — 250M+ open scholarly works, free, no key.

Endpoint: ``https://api.openalex.org/works?search=...``.

OpenAlex strongly recommends a polite-pool email via the ``mailto``
query parameter. Pass one to the constructor to opt in (faster lane,
better rate limits). Without it, requests still work — they just hit
the anonymous pool.
"""
from __future__ import annotations

import json

from ..schema import Work
from .http import HttpResponse, HttpTransport, UrllibTransport

OPENALEX_ENDPOINT = "https://api.openalex.org/works"


class OpenAlexServer:
    """Concrete :class:`SourceServer` for OpenAlex."""

    kind = "openalex"

    def __init__(
        self,
        *,
        mailto: str | None = None,
        transport: HttpTransport | None = None,
    ) -> None:
        self._http = transport or UrllibTransport()
        self._mailto = mailto

    def search(self, query: str, *, limit: int = 10) -> list[Work]:
        if not query.strip():
            return []
        params: dict[str, str] = {
            "search": query,
            "per-page": str(min(max(limit, 1), 200)),
        }
        if self._mailto:
            params["mailto"] = self._mailto
        resp = self._http.get(OPENALEX_ENDPOINT, params=params, timeout=30.0)
        return self._parse(resp)

    def _parse(self, resp: HttpResponse) -> list[Work]:
        if resp.status != 200 or not resp.body:
            return []
        try:
            doc = json.loads(resp.body.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            return []
        out: list[Work] = []
        for row in doc.get("results", []):
            out.append(self._row_to_work(row))
        return out

    def _row_to_work(self, row: dict) -> Work:
        title = (row.get("title") or row.get("display_name") or "").strip()
        doi = (row.get("doi") or "").lstrip("https://doi.org/").lstrip("http://doi.org/")
        openalex_id = (row.get("id") or "").strip()
        year = row.get("publication_year")
        venue = ""
        host = row.get("host_venue") or row.get("primary_location", {}).get("source") or {}
        if isinstance(host, dict):
            venue = (host.get("display_name") or "").strip()
        # Authors are nested under authorships[*].author.display_name.
        authors: list[str] = []
        for au in row.get("authorships", []) or []:
            inner = au.get("author") if isinstance(au, dict) else None
            if isinstance(inner, dict):
                name = (inner.get("display_name") or "").strip()
                if name:
                    authors.append(name)
        # Reconstruct abstract from inverted index if present.
        abstract = ""
        inv = row.get("abstract_inverted_index")
        if isinstance(inv, dict) and inv:
            abstract = _reconstruct_abstract(inv)

        canonical = Work.derive_canonical_id(
            doi=doi,
            openalex_id=openalex_id,
            fallback=f"openalex:{openalex_id or title[:32]}",
        )
        return Work(
            canonical_id=canonical,
            title=title,
            authors=tuple(authors),
            year=int(year) if isinstance(year, int) else None,
            venue=venue,
            abstract=abstract,
            doi=doi,
            openalex_id=openalex_id,
            source_kind=self.kind,
            source_url=openalex_id,
            raw={"cited_by_count": row.get("cited_by_count")},
        )


def _reconstruct_abstract(inverted: dict) -> str:
    """Convert OpenAlex's inverted-index abstract into plain text."""
    if not isinstance(inverted, dict):
        return ""
    positions: list[tuple[int, str]] = []
    for word, idx_list in inverted.items():
        if isinstance(idx_list, list):
            for idx in idx_list:
                if isinstance(idx, int):
                    positions.append((idx, word))
    positions.sort()
    return " ".join(w for _, w in positions)


__all__ = ["OPENALEX_ENDPOINT", "OpenAlexServer"]
