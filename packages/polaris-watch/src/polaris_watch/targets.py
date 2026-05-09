"""Watch-target adapters.

Two adapters ship in v0.2.0; more land in P23 follow-ups (ORCID,
GitHub, Reddit, HN). Each implements :class:`WatchTarget`, returning a
list of :class:`WatchHit` with stable ids the poller can dedupe on.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Any, Protocol

from polaris_mcp.servers.http import HttpResponse, HttpTransport, UrllibTransport

_ATOM_NS = "{http://www.w3.org/2005/Atom}"
ARXIV_QUERY = "http://export.arxiv.org/api/query"


@dataclass(frozen=True)
class WatchHit:
    target_kind: str
    target_id: str
    title: str
    url: str
    summary: str = ""
    published: str = ""
    raw: dict[str, Any] = field(default_factory=dict, hash=False, compare=False)


class WatchTarget(Protocol):
    target_kind: str

    def fetch(self, args: dict[str, Any]) -> list[WatchHit]: ...


@dataclass
class ArxivTopicTarget:
    """Watch a category + keyword filter on arXiv."""

    target_kind: str = "arxiv_topic"
    transport: HttpTransport = field(default_factory=UrllibTransport)

    def fetch(self, args: dict[str, Any]) -> list[WatchHit]:
        category = args.get("category", "").strip()
        keywords = args.get("keywords") or []
        max_results = int(args.get("max_results", 50))
        if not category:
            return []
        kw_clause = ""
        if keywords:
            kw_clause = " AND (" + " OR ".join(
                f"all:\"{kw}\"" for kw in keywords if isinstance(kw, str)
            ) + ")"
        params = {
            "search_query": f"cat:{category}{kw_clause}",
            "start": "0",
            "max_results": str(max(1, min(max_results, 200))),
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }
        resp = self.transport.get(ARXIV_QUERY, params=params, timeout=30.0)
        return self._parse(resp)

    def _parse(self, resp: HttpResponse) -> list[WatchHit]:
        if resp.status != 200 or not resp.body:
            return []
        try:
            root = ET.fromstring(resp.body)
        except ET.ParseError:
            return []
        out: list[WatchHit] = []
        for entry in root.findall(f"{_ATOM_NS}entry"):
            title_el = entry.find(f"{_ATOM_NS}title")
            id_el = entry.find(f"{_ATOM_NS}id")
            sum_el = entry.find(f"{_ATOM_NS}summary")
            pub_el = entry.find(f"{_ATOM_NS}published")
            url = (id_el.text or "").strip() if id_el is not None and id_el.text else ""
            arxiv_id = url.split("/abs/")[-1] if "/abs/" in url else url
            out.append(WatchHit(
                target_kind=self.target_kind,
                target_id=f"arxiv:{arxiv_id}",
                title=(title_el.text or "").strip() if title_el is not None and title_el.text else "",
                url=url,
                summary=(sum_el.text or "").strip() if sum_el is not None and sum_el.text else "",
                published=(pub_el.text or "").strip() if pub_el is not None and pub_el.text else "",
            ))
        return out


@dataclass
class RSSFeedTarget:
    """Generic RSS / Atom feed adapter — minimal, stdlib-only."""

    target_kind: str = "rss_feed"
    transport: HttpTransport = field(default_factory=UrllibTransport)

    def fetch(self, args: dict[str, Any]) -> list[WatchHit]:
        url = args.get("url", "").strip()
        max_items = int(args.get("max_items", 50))
        if not url:
            return []
        resp = self.transport.get(url, timeout=30.0)
        return self._parse(resp, url, max_items)

    def _parse(self, resp: HttpResponse, source_url: str, max_items: int) -> list[WatchHit]:
        if resp.status != 200 or not resp.body:
            return []
        try:
            root = ET.fromstring(resp.body)
        except ET.ParseError:
            return []
        out: list[WatchHit] = []
        # RSS 2.0
        for item in root.iter("item"):
            if len(out) >= max_items:
                break
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            guid = (item.findtext("guid") or link or title).strip()
            desc = (item.findtext("description") or "").strip()
            pub = (item.findtext("pubDate") or "").strip()
            if not (title or link):
                continue
            out.append(WatchHit(
                target_kind=self.target_kind,
                target_id=f"rss:{guid}",
                title=title,
                url=link or source_url,
                summary=desc,
                published=pub,
            ))
        if out:
            return out
        # Atom fallback.
        for entry in root.findall(f"{_ATOM_NS}entry"):
            if len(out) >= max_items:
                break
            title = (entry.findtext(f"{_ATOM_NS}title") or "").strip()
            id_ = (entry.findtext(f"{_ATOM_NS}id") or "").strip()
            link_el = entry.find(f"{_ATOM_NS}link")
            link = link_el.attrib.get("href", "") if link_el is not None else ""
            sum_ = (entry.findtext(f"{_ATOM_NS}summary") or "").strip()
            pub = (entry.findtext(f"{_ATOM_NS}published") or "").strip()
            out.append(WatchHit(
                target_kind=self.target_kind,
                target_id=f"rss:{id_ or link or title}",
                title=title,
                url=link or id_ or source_url,
                summary=sum_,
                published=pub,
            ))
        return out


__all__ = ["ArxivTopicTarget", "RSSFeedTarget", "WatchHit", "WatchTarget"]
