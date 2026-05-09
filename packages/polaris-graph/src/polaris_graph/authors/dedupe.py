"""Author name disambiguation.

Cross-source dedupe is a substantial problem. v0.2.0 ships a small,
deterministic baseline — exact ORCID, then normalised name with
initials handling. P27 follow-ups can add an OpenAlex-driven dedupe.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from .records import AuthorRecord, AuthorStore

_INITIAL_RE = re.compile(r"\b([a-z])(?:\.|\b)", re.IGNORECASE)


def _normalise_name(name: str) -> str:
    s = name.strip().lower()
    s = re.sub(r"\.", " ", s)        # strip dots; commas survive for the L,F check
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def _name_key(name: str) -> str:
    """Key that collapses 'A. Adams' / 'Alice Adams' / 'Adams, Alice' to the same shape."""
    norm = _normalise_name(name)
    # Handle "Last, First" → "First Last" before stripping commas.
    if "," in norm:
        last_part, _, first_part = norm.partition(",")
        norm = f"{first_part.strip()} {last_part.strip()}"
    norm = re.sub(r",", " ", norm)
    norm = re.sub(r"\s+", " ", norm).strip()
    parts = norm.split()
    if not parts:
        return ""
    last = parts[-1]
    initials = "".join(p[0] for p in parts[:-1] if p)
    return f"{initials} {last}".strip()


def dedupe_author_names(names: Iterable[str]) -> dict[str, list[str]]:
    """Group raw names by canonical key. Returns ``{key: [names]}``."""
    groups: dict[str, list[str]] = {}
    for n in names:
        k = _name_key(n)
        if not k:
            continue
        groups.setdefault(k, [])
        if n not in groups[k]:
            groups[k].append(n)
    return groups


@dataclass
class AuthorDeduper:
    """Resolve a raw author name to an :class:`AuthorRecord`."""

    store: AuthorStore

    def resolve(self, name: str, *, orcid: str = "") -> AuthorRecord | None:
        if orcid:
            rec = self.store.get_by_orcid(orcid)
            if rec is not None:
                return rec
        # Try exact then key-collapsed.
        rec = self.store.get_by_name(name)
        if rec is not None:
            return rec
        target = _name_key(name)
        if not target:
            return None
        for r in self.store.all():
            if _name_key(r.name) == target:
                return r
            for alias in r.aliases:
                if _name_key(alias) == target:
                    return r
        return None


__all__ = ["AuthorDeduper", "dedupe_author_names"]
