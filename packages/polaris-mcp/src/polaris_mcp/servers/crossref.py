"""Crossref source server — REST API, free, polite pool via mailto.

Endpoint: ``https://api.crossref.org/works?query=...``. Crossref asks
that polite-pool users include a ``mailto=`` parameter; we pass it
through if the constructor was given one.
"""
from __future__ import annotations

import json

from ..schema import Work
from .http import HttpResponse, HttpTransport, UrllibTransport

CROSSREF_ENDPOINT = "https://api.crossref.org/works"


class CrossrefServer:
    """Concrete :class:`SourceServer` for Crossref."""

    kind = "crossref"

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
            "query": query,
            "rows": str(min(max(limit, 1), 100)),
        }
        if self._mailto:
            params["mailto"] = self._mailto
        resp = self._http.get(CROSSREF_ENDPOINT, params=params, timeout=30.0)
        return self._parse(resp)

    def _parse(self, resp: HttpResponse) -> list[Work]:
        if resp.status != 200 or not resp.body:
            return []
        try:
            doc = json.loads(resp.body.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            return []
        items = (doc.get("message") or {}).get("items") or []
        return [self._row_to_work(row) for row in items if isinstance(row, dict)]

    def _row_to_work(self, row: dict) -> Work:
        title_list = row.get("title") or []
        title = (title_list[0].strip() if title_list else "")
        doi = (row.get("DOI") or "").strip()
        venue = ""
        cont = row.get("container-title") or []
        if cont:
            venue = cont[0].strip()
        year = None
        issued = row.get("issued") or {}
        date_parts = issued.get("date-parts") or []
        if date_parts and isinstance(date_parts[0], list) and date_parts[0]:
            try:
                year = int(date_parts[0][0])
            except (TypeError, ValueError):
                year = None
        authors: list[str] = []
        for a in row.get("author") or []:
            if not isinstance(a, dict):
                continue
            given = (a.get("given") or "").strip()
            family = (a.get("family") or "").strip()
            full = " ".join(p for p in (given, family) if p)
            if full:
                authors.append(full)
        abstract = (row.get("abstract") or "").strip()

        canonical = Work.derive_canonical_id(
            doi=doi,
            fallback=f"crossref:{doi or title[:32]}",
        )
        return Work(
            canonical_id=canonical,
            title=title,
            authors=tuple(authors),
            year=year,
            venue=venue,
            abstract=abstract,
            doi=doi,
            source_kind=self.kind,
            source_url=row.get("URL") or "",
            raw={"is-referenced-by-count": row.get("is-referenced-by-count")},
        )


__all__ = ["CROSSREF_ENDPOINT", "CrossrefServer"]
