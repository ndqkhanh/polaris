"""Authority signals — venue tier + author h-index.

A small, explicit signal mix. ``AuthoritySignals`` keeps two file-backed
maps (``venue_tiers.jsonl``, ``author_h.jsonl``) and exposes lookups
the trust labeller consults. The signals are advisory: they elevate
or demote a tier within the existing taxonomy; they do not invent new
tiers.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class AuthoritySignals:
    venue_tiers_path: Path | str = ""
    author_h_path: Path | str = ""
    venue_tiers: dict[str, str] = None      # venue_name -> "A*" / "A" / "B" / "C"
    author_h: dict[str, int] = None         # author_name -> h-index

    def __post_init__(self) -> None:
        if self.venue_tiers is None:
            self.venue_tiers = {}
        if self.author_h is None:
            self.author_h = {}
        if self.venue_tiers_path:
            self._load_jsonl(Path(self.venue_tiers_path), self.venue_tiers, str)
        if self.author_h_path:
            self._load_jsonl(Path(self.author_h_path), self.author_h, int)

    def venue_tier(self, venue: str) -> str:
        return self.venue_tiers.get(venue.strip(), "")

    def author_hindex(self, name: str) -> int:
        return int(self.author_h.get(name.strip(), 0))

    @staticmethod
    def _load_jsonl(path: Path, target: dict, value_cast) -> None:
        if not path.exists():
            return
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                key = row.get("name") or row.get("venue") or row.get("author") or ""
                val = row.get("value")
                if key:
                    try:
                        target[str(key)] = value_cast(val)
                    except (TypeError, ValueError):
                        continue


__all__ = ["AuthoritySignals"]
