"""ORCID-shaped author records on disk.

The storage format is JSONL — one row per author. We do not pull from
ORCID directly here; the daemon's ``bibliography_watch`` idle policy
(P23 + P27) is the writer.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock


@dataclass
class AuthorRecord:
    name: str
    orcid: str = ""
    aliases: tuple[str, ...] = ()
    affiliations: tuple[tuple[str, int, int], ...] = ()    # (institution, start_year, end_year)
    consent_to_track: bool = False

    def to_json(self) -> dict:
        return {
            "name": self.name,
            "orcid": self.orcid,
            "aliases": list(self.aliases),
            "affiliations": [list(a) for a in self.affiliations],
            "consent_to_track": self.consent_to_track,
        }

    @classmethod
    def from_json(cls, row: dict) -> "AuthorRecord":
        affs = []
        for a in row.get("affiliations", []) or []:
            if isinstance(a, list) and len(a) == 3:
                try:
                    affs.append((str(a[0]), int(a[1]), int(a[2])))
                except (TypeError, ValueError):
                    continue
        return cls(
            name=str(row.get("name", "")),
            orcid=str(row.get("orcid", "")),
            aliases=tuple(row.get("aliases", []) or ()),
            affiliations=tuple(affs),
            consent_to_track=bool(row.get("consent_to_track", False)),
        )


@dataclass
class AuthorStore:
    """JSONL-backed store of :class:`AuthorRecord`."""

    path: Path | str
    _by_orcid: dict[str, AuthorRecord] = field(default_factory=dict)
    _by_name: dict[str, AuthorRecord] = field(default_factory=dict)
    _lock: Lock = field(default_factory=Lock, compare=False)

    def __post_init__(self) -> None:
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def add(self, record: AuthorRecord) -> AuthorRecord:
        with self._lock:
            if record.orcid:
                self._by_orcid[record.orcid] = record
            self._by_name[record.name] = record
            with Path(self.path).open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record.to_json(), sort_keys=True))
                fh.write("\n")
        return record

    def get_by_orcid(self, orcid: str) -> AuthorRecord | None:
        return self._by_orcid.get(orcid)

    def get_by_name(self, name: str) -> AuthorRecord | None:
        return self._by_name.get(name)

    def all(self) -> list[AuthorRecord]:
        seen: set[int] = set()
        out: list[AuthorRecord] = []
        for r in list(self._by_orcid.values()) + list(self._by_name.values()):
            if id(r) in seen:
                continue
            seen.add(id(r))
            out.append(r)
        return out

    def _load(self) -> None:
        p = Path(self.path)
        if not p.exists():
            return
        with p.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row = AuthorRecord.from_json(json.loads(line))
                if row.orcid:
                    self._by_orcid[row.orcid] = row
                if row.name:
                    self._by_name[row.name] = row


__all__ = ["AuthorRecord", "AuthorStore"]
