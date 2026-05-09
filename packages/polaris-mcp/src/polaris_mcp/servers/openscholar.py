"""OpenScholar source server — AI2 / UW 45M-paper open-access datastore (P30).

[OpenScholar (arXiv 2411.14199)](https://arxiv.org/abs/2411.14199),
*Nature* Feb 2026, ships an open datastore of ~45M open-access papers
plus a custom retriever and a specialised 8B model that ties human
citation accuracy. This server exposes the datastore as a Polaris
federation source.

Three endpoints are surfaced:

* ``/search`` — passage-level retrieval over the datastore.
* ``/paper/{id}`` — paper-level metadata for a returned passage.
* ``/paper/{id}/passages`` — chunked passages of a known paper.

Trust tier is resolved at fetch time:
* PubMed-indexed venues → ``T1-PEER-REVIEWED``.
* bioRxiv / medRxiv / preprint with no venue → ``T2-PREPRINT``.
* Anything else → ``T2-PREPRINT`` (default conservative).
* Closed-access licences → refused at the BL-OPENSCHOLAR-LICENCE gate
  before the passage enters Polaris.

The default endpoint is configurable so the user can point at a local
mirror or a self-hosted retriever.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from ..schema import Work
from .http import HttpResponse, HttpTransport, UrllibTransport

OPENSCHOLAR_DEFAULT_ENDPOINT: str = "https://open-scholar.allen.ai/v1"

_BRIGHT_LINE_LICENCE: str = "BL-OPENSCHOLAR-LICENCE"

# Venues (case-insensitive substring match) that resolve passages to T1.
_T1_VENUE_HINTS: tuple[str, ...] = (
    "pubmed",
    "ncbi.nlm.nih.gov",
    "nature",
    "science",
    "cell",
    "neurips",
    "iclr",
    "icml",
    "acl",
    "emnlp",
)
_T2_VENUE_HINTS: tuple[str, ...] = (
    "biorxiv",
    "medrxiv",
    "chemrxiv",
    "ssrn",
    "arxiv",
)
_OPEN_LICENCES: tuple[str, ...] = (
    "cc-by",
    "cc0",
    "cc-by-sa",
    "cc-by-nc",
    "cc-by-nd",
    "cc-by-nc-sa",
    "cc-by-nc-nd",
    "open-access",
    "public-domain",
)


@dataclass(frozen=True)
class Passage:
    """One retrieved passage with paper-level provenance.

    ``passage_offset`` is the character offset into the source paper's
    full text; the federation cache uses ``(canonical_id,
    passage_offset)`` to dedupe across queries.
    """

    canonical_id: str       # parent Work.canonical_id
    passage_id: str         # OpenScholar passage id
    passage_offset: int
    text: str
    paper_title: str = ""
    venue: str = ""
    licence: str = ""
    trust_tier: str = "T2-PREPRINT"

    def to_json(self) -> dict[str, Any]:
        return {
            "canonical_id": self.canonical_id,
            "passage_id": self.passage_id,
            "passage_offset": self.passage_offset,
            "text": self.text,
            "paper_title": self.paper_title,
            "venue": self.venue,
            "licence": self.licence,
            "trust_tier": self.trust_tier,
        }


def resolve_passage_tier(*, venue: str = "", source_url: str = "") -> str:
    """Map a passage's venue / source URL to its starting trust tier."""
    blob = f"{venue} {source_url}".lower()
    if any(h in blob for h in _T1_VENUE_HINTS):
        return "T1-PEER-REVIEWED"
    if any(h in blob for h in _T2_VENUE_HINTS):
        return "T2-PREPRINT"
    if not venue:
        return "T2-PREPRINT"
    return "T2-PREPRINT"


def is_open_licence(licence: str) -> bool:
    """BL-OPENSCHOLAR-LICENCE: only fetch passages with an open licence."""
    norm = (licence or "").strip().lower()
    if not norm:
        return False
    return any(norm == lic or norm.startswith(lic) for lic in _OPEN_LICENCES)


@dataclass
class OpenScholarServer:
    """Concrete federation source for OpenScholar.

    Constructor accepts an optional endpoint override and an HTTP
    transport (defaulting to the stdlib urllib transport, matching the
    rest of polaris-mcp). All network calls are testable via
    ``FakeTransport``.
    """

    kind: str = "openscholar"
    endpoint: str = OPENSCHOLAR_DEFAULT_ENDPOINT
    transport: HttpTransport = field(default_factory=UrllibTransport)
    api_token: str = ""

    def search(self, query: str, *, limit: int = 10) -> list[Passage]:
        """Passage-level retrieval. Closed-access passages are filtered."""
        if not query.strip():
            return []
        params = {"q": query, "limit": str(min(max(limit, 1), 100))}
        resp = self._http_get(f"{self.endpoint}/search", params=params)
        return self._parse_search(resp)

    def paper(self, canonical_id: str) -> Work | None:
        if not canonical_id:
            return None
        resp = self._http_get(f"{self.endpoint}/paper/{canonical_id}")
        return self._parse_paper(resp)

    def passages(self, canonical_id: str, *, limit: int = 10) -> list[Passage]:
        if not canonical_id:
            return []
        params = {"limit": str(min(max(limit, 1), 100))}
        resp = self._http_get(f"{self.endpoint}/paper/{canonical_id}/passages", params=params)
        return self._parse_search(resp)

    # --- internal -------------------------------------------------------

    def _http_get(self, url: str, *, params: dict[str, str] | None = None) -> HttpResponse:
        headers: dict[str, str] = {}
        if self.api_token:
            headers["Authorization"] = f"Bearer {self.api_token}"
        return self.transport.get(url, params=params, headers=headers, timeout=30.0)

    def _parse_search(self, resp: HttpResponse) -> list[Passage]:
        if resp.status != 200 or not resp.body:
            return []
        try:
            doc = json.loads(resp.body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return []
        results = doc.get("passages") or doc.get("results") or []
        out: list[Passage] = []
        for row in results:
            passage = self._row_to_passage(row)
            if passage is None:
                continue
            if not is_open_licence(passage.licence):
                # BL-OPENSCHOLAR-LICENCE — drop closed-access rows
                # before they become Evidence. The decision is logged
                # by the caller (router) on the next layer up.
                continue
            out.append(passage)
        return out

    def _parse_paper(self, resp: HttpResponse) -> Work | None:
        if resp.status != 200 or not resp.body:
            return None
        try:
            row = json.loads(resp.body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        return self._row_to_work(row)

    def _row_to_passage(self, row: dict[str, Any]) -> Passage | None:
        canonical = self._row_canonical_id(row)
        if not canonical:
            return None
        venue = str(row.get("venue", ""))
        source_url = str(row.get("source_url", ""))
        return Passage(
            canonical_id=canonical,
            passage_id=str(row.get("passage_id", row.get("id", ""))),
            passage_offset=int(row.get("passage_offset", 0)),
            text=str(row.get("text", "")),
            paper_title=str(row.get("title", "")),
            venue=venue,
            licence=str(row.get("licence", row.get("license", ""))),
            trust_tier=resolve_passage_tier(venue=venue, source_url=source_url),
        )

    def _row_to_work(self, row: dict[str, Any]) -> Work | None:
        canonical = self._row_canonical_id(row)
        if not canonical:
            return None
        return Work(
            canonical_id=canonical,
            title=str(row.get("title", "")),
            authors=tuple(str(a) for a in row.get("authors", [])),
            year=int(row["year"]) if isinstance(row.get("year"), int) else None,
            venue=str(row.get("venue", "")),
            abstract=str(row.get("abstract", "")),
            doi=str(row.get("doi", "")),
            arxiv_id=str(row.get("arxiv_id", "")),
            s2_id=str(row.get("s2_id", "")),
            openalex_id=str(row.get("openalex_id", "")),
            source_kind=self.kind,
            source_url=str(row.get("source_url", "")),
            raw=row,
        )

    @staticmethod
    def _row_canonical_id(row: dict[str, Any]) -> str:
        try:
            return Work.derive_canonical_id(
                doi=str(row.get("doi", "")),
                arxiv_id=str(row.get("arxiv_id", "")),
                s2_id=str(row.get("s2_id", "")),
                openalex_id=str(row.get("openalex_id", "")),
                fallback=f"openscholar:{row.get('passage_id', row.get('id', ''))}",
            )
        except ValueError:
            return ""


__all__ = [
    "OPENSCHOLAR_DEFAULT_ENDPOINT",
    "OpenScholarServer",
    "Passage",
    "is_open_licence",
    "resolve_passage_tier",
]
