"""Retraction Watch DB — file-backed JSONL of retracted DOIs.

The Retraction Watch dataset distributes a CSV; we ship a tiny JSONL
loader so the package itself stays free of heavy dependencies. The
``ingest_csv`` helper imports a CSV-on-disk into the JSONL store; the
daemon's housekeeping idle policy refreshes it.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class RetractionRecord:
    doi: str
    reason: str = ""
    retraction_date: str = ""

    def to_json(self) -> dict:
        return {
            "doi": self.doi.lower(),
            "reason": self.reason,
            "retraction_date": self.retraction_date,
        }

    @classmethod
    def from_json(cls, row: dict) -> "RetractionRecord":
        return cls(
            doi=str(row.get("doi", "")).lower(),
            reason=str(row.get("reason", "")),
            retraction_date=str(row.get("retraction_date", "")),
        )


class RetractionWatchDB:
    """JSONL-backed retracted-DOI index."""

    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._by_doi: dict[str, RetractionRecord] = {}
        self._load()

    @property
    def path(self) -> Path:
        return self._path

    def __len__(self) -> int:
        return len(self._by_doi)

    def add(self, record: RetractionRecord) -> None:
        self._by_doi[record.doi] = record
        with self._path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record.to_json(), sort_keys=True))
            fh.write("\n")

    def add_many(self, records: Iterable[RetractionRecord]) -> None:
        for r in records:
            self.add(r)

    def is_retracted(self, doi: str) -> bool:
        return self._normalise(doi) in self._by_doi

    def get(self, doi: str) -> RetractionRecord | None:
        return self._by_doi.get(self._normalise(doi))

    def ingest_csv(
        self,
        csv_path: Path | str,
        *,
        doi_column: str = "OriginalPaperDOI",
        reason_column: str = "RetractionNature",
        date_column: str = "RetractionDate",
    ) -> int:
        """Import a Retraction Watch CSV and return rows imported."""
        added = 0
        with Path(csv_path).open("r", encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                doi = str(row.get(doi_column, "")).strip()
                if not doi:
                    continue
                self.add(
                    RetractionRecord(
                        doi=doi,
                        reason=str(row.get(reason_column, "")).strip(),
                        retraction_date=str(row.get(date_column, "")).strip(),
                    )
                )
                added += 1
        return added

    @staticmethod
    def _normalise(doi: str) -> str:
        s = doi.strip().lower()
        for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
            if s.startswith(prefix):
                s = s[len(prefix):]
        return s

    def _load(self) -> None:
        if not self._path.exists():
            return
        with self._path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = RetractionRecord.from_json(json.loads(line))
                if rec.doi:
                    self._by_doi[rec.doi] = rec


__all__ = ["RetractionRecord", "RetractionWatchDB"]
