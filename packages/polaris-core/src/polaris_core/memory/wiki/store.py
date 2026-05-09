"""Markdown + frontmatter Research Wiki.

Each page is one ``.md`` file under ``<program_dir>/wiki/``:

    ---
    title: "Calibrating ResNet-50"
    tags: ["calibration", "resnet"]
    sources: ["program_graph:paper-arxiv-1234.5678"]
    updated_ts: 1714670000.0
    ---

    Body in markdown ...

We use a tiny home-grown frontmatter parser so the core has zero
external runtime deps (block 16 keeps the kernel lean). Only the YAML
*subset* we use (string scalars, lists of strings, floats) is supported —
anything fancier is a smell and should be normalised at write time.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_SLUG_RE = re.compile(r"[^a-z0-9]+")
_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def slugify(title: str) -> str:
    """Lowercase, collapse non-alphanum to ``-``, trim hyphens."""
    if not title.strip():
        raise ValueError("slugify: title is empty")
    s = _SLUG_RE.sub("-", title.lower()).strip("-")
    if not s:
        raise ValueError(f"slugify: title {title!r} reduces to empty slug")
    return s


@dataclass
class WikiPage:
    """One wiki page in memory."""

    slug: str
    title: str
    body: str
    tags: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    updated_ts: float = 0.0

    def to_markdown(self) -> str:
        meta = {
            "title": self.title,
            "tags": list(self.tags),
            "sources": list(self.sources),
            "updated_ts": self.updated_ts,
        }
        return _emit_frontmatter(meta) + self.body.rstrip("\n") + "\n"


class ResearchWiki:
    """Filesystem wiki store keyed by slug."""

    def __init__(self, program_dir: Path | str) -> None:
        self._dir = Path(program_dir) / "wiki"
        self._dir.mkdir(parents=True, exist_ok=True)

    @property
    def root(self) -> Path:
        return self._dir

    def write(
        self,
        title: str,
        body: str,
        *,
        slug: str | None = None,
        tags: list[str] | None = None,
        sources: list[str] | None = None,
    ) -> WikiPage:
        page_slug = slug or slugify(title)
        page = WikiPage(
            slug=page_slug,
            title=title,
            body=body,
            tags=list(tags or []),
            sources=list(sources or []),
            updated_ts=time.time(),
        )
        path = self._dir / f"{page_slug}.md"
        path.write_text(page.to_markdown(), encoding="utf-8")
        return page

    def read(self, slug: str) -> WikiPage:
        path = self._dir / f"{slug}.md"
        if not path.exists():
            raise KeyError(f"unknown wiki slug {slug!r}")
        text = path.read_text(encoding="utf-8")
        meta, body = _parse_frontmatter(text)
        return WikiPage(
            slug=slug,
            title=str(meta.get("title", slug)),
            body=body,
            tags=[str(t) for t in (meta.get("tags") or [])],
            sources=[str(s) for s in (meta.get("sources") or [])],
            updated_ts=float(meta.get("updated_ts", 0.0)),
        )

    def has(self, slug: str) -> bool:
        return (self._dir / f"{slug}.md").exists()

    def slugs(self) -> tuple[str, ...]:
        return tuple(sorted(p.stem for p in self._dir.glob("*.md")))

    def search_tag(self, tag: str) -> tuple[WikiPage, ...]:
        out: list[WikiPage] = []
        for slug in self.slugs():
            page = self.read(slug)
            if tag in page.tags:
                out.append(page)
        return tuple(out)


# --- minimal YAML emitter / parser ---------------------------------------

def _emit_frontmatter(meta: dict[str, Any]) -> str:
    """Emit our YAML subset deterministically (sorted keys, JSON values).

    We use ``json.dumps`` for scalars and lists — JSON is a YAML subset
    for our purposes, and json's sort_keys + ensure_ascii=False gives us
    deterministic output without a yaml dep.
    """
    lines = ["---"]
    for k in sorted(meta):
        v = meta[k]
        if isinstance(v, list):
            lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
        else:
            lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def _parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse ``---\\n...\\n---\\n<body>``. Empty frontmatter → empty dict."""
    m = _FRONTMATTER_RE.match(text)
    if not m:
        return {}, text
    raw = m.group(1)
    body = text[m.end():]
    meta: dict[str, Any] = {}
    for line in raw.splitlines():
        line = line.rstrip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        k, _, raw_v = line.partition(":")
        meta[k.strip()] = json.loads(raw_v.strip())
    return meta, body


__all__ = ["ResearchWiki", "WikiPage", "slugify"]
