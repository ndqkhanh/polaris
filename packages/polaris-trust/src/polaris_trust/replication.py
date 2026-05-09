"""Replication tracker — JSONL of (replicated_doi, replicating_doi)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ReplicationLink:
    original_doi: str
    replicating_doi: str
    outcome: str = ""        # "supports", "partial", "refutes", ""


@dataclass
class ReplicationTracker:
    path: Path | str = ""
    links: list[ReplicationLink] = None

    def __post_init__(self) -> None:
        if self.links is None:
            self.links = []
        if self.path:
            self._load(Path(self.path))

    def replications_of(self, doi: str) -> list[ReplicationLink]:
        d = self._norm(doi)
        return [link for link in self.links if self._norm(link.original_doi) == d]

    def has_replication(self, doi: str) -> bool:
        return bool(self.replications_of(doi))

    def add(self, link: ReplicationLink) -> None:
        self.links.append(link)
        if self.path:
            with Path(self.path).open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(
                    {
                        "original_doi": link.original_doi,
                        "replicating_doi": link.replicating_doi,
                        "outcome": link.outcome,
                    },
                    sort_keys=True,
                ))
                fh.write("\n")

    @staticmethod
    def _norm(doi: str) -> str:
        s = doi.strip().lower()
        for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
            if s.startswith(prefix):
                s = s[len(prefix):]
        return s

    def _load(self, path: Path) -> None:
        if not path.exists():
            return
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                self.links.append(ReplicationLink(
                    original_doi=str(row.get("original_doi", "")),
                    replicating_doi=str(row.get("replicating_doi", "")),
                    outcome=str(row.get("outcome", "")),
                ))


__all__ = ["ReplicationLink", "ReplicationTracker"]
