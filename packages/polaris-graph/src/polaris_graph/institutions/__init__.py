"""Institutions (P27) — ROR-shaped registry."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Institution:
    ror_id: str
    name: str
    aliases: tuple[str, ...] = ()
    country: str = ""

    def to_json(self) -> dict:
        return {
            "ror_id": self.ror_id,
            "name": self.name,
            "aliases": list(self.aliases),
            "country": self.country,
        }

    @classmethod
    def from_json(cls, row: dict) -> "Institution":
        return cls(
            ror_id=str(row.get("ror_id", "")),
            name=str(row.get("name", "")),
            aliases=tuple(row.get("aliases", []) or ()),
            country=str(row.get("country", "")),
        )


@dataclass
class InstitutionStore:
    path: Path | str
    _by_id: dict[str, Institution] = field(default_factory=dict)
    _by_name: dict[str, Institution] = field(default_factory=dict)

    def __post_init__(self) -> None:
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def add(self, inst: Institution) -> None:
        if inst.ror_id:
            self._by_id[inst.ror_id] = inst
        self._by_name[inst.name.lower()] = inst
        for a in inst.aliases:
            self._by_name[a.lower()] = inst
        with Path(self.path).open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(inst.to_json(), sort_keys=True))
            fh.write("\n")

    def get_by_ror(self, ror_id: str) -> Institution | None:
        return self._by_id.get(ror_id)

    def get_by_name(self, name: str) -> Institution | None:
        return self._by_name.get((name or "").lower())

    def _load(self) -> None:
        p = Path(self.path)
        if not p.exists():
            return
        with p.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                inst = Institution.from_json(json.loads(line))
                if inst.ror_id:
                    self._by_id[inst.ror_id] = inst
                if inst.name:
                    self._by_name[inst.name.lower()] = inst
                for a in inst.aliases:
                    self._by_name[a.lower()] = inst


__all__ = ["Institution", "InstitutionStore"]
