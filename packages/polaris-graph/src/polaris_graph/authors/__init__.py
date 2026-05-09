"""Author memory (P27) — ORCID-shaped records + name disambiguation."""
from __future__ import annotations

from .dedupe import AuthorDeduper, dedupe_author_names
from .records import AuthorRecord, AuthorStore

__all__ = ["AuthorDeduper", "AuthorRecord", "AuthorStore", "dedupe_author_names"]
