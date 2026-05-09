"""Citation-graph backbone — OpenAlex primary, Semantic Scholar overlay.

The backbone is intentionally small. It exposes:

- :meth:`GraphBackbone.get_work` — fetch one Work by canonical id.
- :meth:`GraphBackbone.references` — outgoing edges (works this Work cites).
- :meth:`GraphBackbone.cited_by` — incoming edges (works that cite this Work).

OpenAlex is primary because of its open licence and broad coverage.
:class:`S2Overlay` joins Semantic Scholar fields (TLDR, influential
citation flag) when a Work has an S2 id available. Both clients accept
an injectable :class:`HttpTransport` so tests stay hermetic.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Protocol

from polaris_mcp.schema import Work
from polaris_mcp.servers.http import HttpResponse, HttpTransport, UrllibTransport

OPENALEX_WORKS = "https://api.openalex.org/works"
S2_GRAPH = "https://api.semanticscholar.org/graph/v1/paper"


class GraphBackbone(Protocol):
    """Surface every backbone implementation honours."""

    def get_work(self, canonical_id: str) -> Work | None: ...
    def references(self, canonical_id: str, *, limit: int = 25) -> list[Work]: ...
    def cited_by(self, canonical_id: str, *, limit: int = 25) -> list[Work]: ...


@dataclass
class OpenAlexBackbone:
    """OpenAlex-backed :class:`GraphBackbone`."""

    transport: HttpTransport = field(default_factory=UrllibTransport)
    mailto: str | None = None

    def get_work(self, canonical_id: str) -> Work | None:
        url, params = self._url_for_id(canonical_id)
        if url is None:
            return None
        resp = self.transport.get(url, params=params, timeout=30.0)
        return self._parse_work(resp)

    def references(self, canonical_id: str, *, limit: int = 25) -> list[Work]:
        work = self.get_work(canonical_id)
        if work is None:
            return []
        ref_ids = work.raw.get("referenced_works") or []
        return self._fetch_many(ref_ids[:limit])

    def cited_by(self, canonical_id: str, *, limit: int = 25) -> list[Work]:
        url = OPENALEX_WORKS
        params: dict[str, str] = {
            "filter": f"cites:{self._strip_openalex(canonical_id)}",
            "per-page": str(min(max(limit, 1), 200)),
        }
        if self.mailto:
            params["mailto"] = self.mailto
        resp = self.transport.get(url, params=params, timeout=30.0)
        return self._parse_results(resp)

    # ----- helpers -------------------------------------------------------
    def _url_for_id(self, canonical_id: str) -> tuple[str | None, dict[str, str] | None]:
        params: dict[str, str] = {}
        if self.mailto:
            params["mailto"] = self.mailto
        if canonical_id.startswith("doi:"):
            return f"{OPENALEX_WORKS}/doi:{canonical_id[4:]}", params or None
        if canonical_id.startswith("openalex:"):
            return f"{OPENALEX_WORKS}/{canonical_id[9:]}", params or None
        if canonical_id.startswith("arxiv:"):
            params["filter"] = f"ids.arxiv:{canonical_id[6:]}"
            return OPENALEX_WORKS, params
        return None, None

    def _strip_openalex(self, canonical_id: str) -> str:
        if canonical_id.startswith("openalex:"):
            return canonical_id[9:]
        return canonical_id

    def _fetch_many(self, ids: list[str]) -> list[Work]:
        out: list[Work] = []
        for raw in ids:
            cid = raw if raw.startswith("openalex:") else f"openalex:{raw}"
            w = self.get_work(cid)
            if w is not None:
                out.append(w)
        return out

    def _parse_work(self, resp: HttpResponse) -> Work | None:
        if resp.status != 200 or not resp.body:
            return None
        try:
            doc = json.loads(resp.body.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            return None
        if isinstance(doc, dict) and doc.get("results") is not None:
            results = doc.get("results") or []
            if not results:
                return None
            return _row_to_work(results[0])
        return _row_to_work(doc)

    def _parse_results(self, resp: HttpResponse) -> list[Work]:
        if resp.status != 200 or not resp.body:
            return []
        try:
            doc = json.loads(resp.body.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            return []
        return [_row_to_work(r) for r in doc.get("results") or [] if isinstance(r, dict)]


def _row_to_work(row: dict) -> Work:
    title = (row.get("title") or row.get("display_name") or "").strip()
    doi = (row.get("doi") or "").lstrip("https://doi.org/").lstrip("http://doi.org/")
    openalex_id = (row.get("id") or "").strip()
    year = row.get("publication_year")
    venue = ""
    host = row.get("host_venue") or row.get("primary_location", {}).get("source") or {}
    if isinstance(host, dict):
        venue = (host.get("display_name") or "").strip()
    authors: list[str] = []
    for au in row.get("authorships", []) or []:
        inner = au.get("author") if isinstance(au, dict) else None
        if isinstance(inner, dict):
            name = (inner.get("display_name") or "").strip()
            if name:
                authors.append(name)
    cid = Work.derive_canonical_id(
        doi=doi,
        openalex_id=openalex_id,
        fallback=f"openalex:{openalex_id or title[:32]}",
    )
    return Work(
        canonical_id=cid,
        title=title,
        authors=tuple(authors),
        year=int(year) if isinstance(year, int) else None,
        venue=venue,
        doi=doi,
        openalex_id=openalex_id,
        source_kind="openalex",
        source_url=openalex_id,
        raw={
            "referenced_works": list(row.get("referenced_works") or []),
            "cited_by_count": row.get("cited_by_count"),
        },
    )


@dataclass
class S2Overlay:
    """Optional Semantic Scholar overlay — adds TLDR and influential-citation flags."""

    transport: HttpTransport = field(default_factory=UrllibTransport)

    def annotate(self, work: Work) -> dict[str, Any]:
        if not work.doi and not work.s2_id:
            return {}
        ident = work.s2_id or f"DOI:{work.doi}"
        url = f"{S2_GRAPH}/{ident}"
        resp = self.transport.get(url, params={"fields": "tldr,citationCount"}, timeout=30.0)
        if resp.status != 200 or not resp.body:
            return {}
        try:
            doc = json.loads(resp.body.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            return {}
        return {
            "tldr": (doc.get("tldr") or {}).get("text") if isinstance(doc.get("tldr"), dict) else None,
            "citation_count": doc.get("citationCount"),
        }


__all__ = ["GraphBackbone", "OpenAlexBackbone", "S2Overlay"]
