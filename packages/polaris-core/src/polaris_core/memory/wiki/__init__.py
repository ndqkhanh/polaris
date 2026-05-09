"""Research Wiki — block 04.

Markdown pages with YAML frontmatter, slug-addressable. Designed to be
checked into git: a researcher can read every page without launching
Polaris.
"""
from __future__ import annotations

from .store import ResearchWiki, WikiPage

__all__ = ["ResearchWiki", "WikiPage"]
