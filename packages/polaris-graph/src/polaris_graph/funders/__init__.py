"""Funder Registry (P27) — Crossref Funder Registry shape + COI checks."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class Funder:
    funder_id: str
    name: str
    country: str = ""

    def to_json(self) -> dict:
        return {"funder_id": self.funder_id, "name": self.name, "country": self.country}

    @classmethod
    def from_json(cls, row: dict) -> "Funder":
        return cls(
            funder_id=str(row.get("funder_id", "")),
            name=str(row.get("name", "")),
            country=str(row.get("country", "")),
        )


@dataclass(frozen=True)
class FundingLink:
    work_doi: str
    funder_id: str
    grant: str = ""


@dataclass
class FundingRegistry:
    """JSONL-backed funder registry + funding links."""

    funders_path: Path | str
    links_path: Path | str
    _funders: dict[str, Funder] = field(default_factory=dict)
    _links: list[FundingLink] = field(default_factory=list)

    def __post_init__(self) -> None:
        Path(self.funders_path).parent.mkdir(parents=True, exist_ok=True)
        Path(self.links_path).parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def add_funder(self, funder: Funder) -> None:
        self._funders[funder.funder_id] = funder
        with Path(self.funders_path).open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(funder.to_json(), sort_keys=True))
            fh.write("\n")

    def add_link(self, link: FundingLink) -> None:
        self._links.append(link)
        with Path(self.links_path).open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "work_doi": link.work_doi,
                "funder_id": link.funder_id,
                "grant": link.grant,
            }, sort_keys=True))
            fh.write("\n")

    def funders_for_doi(self, doi: str) -> list[Funder]:
        d = doi.strip().lower()
        out: list[Funder] = []
        for link in self._links:
            if link.work_doi.lower() == d and link.funder_id in self._funders:
                out.append(self._funders[link.funder_id])
        return out

    def conflicts(
        self,
        *,
        author_funders_by_doi: dict[str, list[str]],
        cited_dois: Iterable[str],
    ) -> list[tuple[str, str]]:
        """Return ``(cited_doi, funder_id)`` pairs where a cited paper shares a funder
        with the author's known papers — i.e. a structural COI signal.
        """
        author_funder_ids: set[str] = set()
        for fids in author_funders_by_doi.values():
            author_funder_ids.update(fids)
        out: list[tuple[str, str]] = []
        for cd in cited_dois:
            for f in self.funders_for_doi(cd):
                if f.funder_id in author_funder_ids:
                    out.append((cd, f.funder_id))
        return out

    def _load(self) -> None:
        fp = Path(self.funders_path)
        if fp.exists():
            with fp.open("r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        f = Funder.from_json(json.loads(line))
                        if f.funder_id:
                            self._funders[f.funder_id] = f
        lp = Path(self.links_path)
        if lp.exists():
            with lp.open("r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        row = json.loads(line)
                        self._links.append(FundingLink(
                            work_doi=str(row.get("work_doi", "")),
                            funder_id=str(row.get("funder_id", "")),
                            grant=str(row.get("grant", "")),
                        ))


__all__ = ["Funder", "FundingLink", "FundingRegistry"]
