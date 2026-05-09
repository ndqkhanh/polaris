"""Know-How Library — curated biomedical protocols (v2.4 P41).

Biomni's "Know-How Library" pairs the datalake with curated protocol
entries (wet-lab procedures, analysis pipelines, regulatory checklists)
that are versioned, tier-tagged, and reviewed. This module ships the
registry; protocol authoring is operator work.

Each :class:`ProtocolEntry` carries a ``trust_tier`` so downstream
ClaimGate / TrustGateHook can distinguish a peer-reviewed protocol
(e.g. published in *Cell*) from a community-shared lab notebook.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any


@dataclass(frozen=True)
class ProtocolEntry:
    """One curated protocol."""

    protocol_id: str
    title: str
    version: str
    trust_tier: str = "T2-PREPRINT"     # see polaris-trust tier taxonomy
    licence: str = ""
    body_md: str = ""
    reviewer: str = ""                  # who curated it
    created_ts: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict, compare=False)

    def to_json(self) -> dict[str, Any]:
        return {
            "protocol_id": self.protocol_id,
            "title": self.title,
            "version": self.version,
            "trust_tier": self.trust_tier,
            "licence": self.licence,
            "body_md": self.body_md,
            "reviewer": self.reviewer,
            "created_ts": self.created_ts,
            "extra": dict(self.extra),
        }

    @classmethod
    def from_json(cls, row: dict[str, Any]) -> "ProtocolEntry":
        return cls(
            protocol_id=str(row["protocol_id"]),
            title=str(row.get("title", "")),
            version=str(row.get("version", "")),
            trust_tier=str(row.get("trust_tier", "T2-PREPRINT")),
            licence=str(row.get("licence", "")),
            body_md=str(row.get("body_md", "")),
            reviewer=str(row.get("reviewer", "")),
            created_ts=float(row.get("created_ts", 0.0)),
            extra=dict(row.get("extra", {}) or {}),
        )


class KnowHowLibrary:
    """File-backed registry of curated protocols."""

    def __init__(self, root: Path | str) -> None:
        self._root = Path(root)
        self._root.mkdir(parents=True, exist_ok=True)
        self._index_path = self._root / "protocols.jsonl"
        self._lock = Lock()
        self._entries: dict[str, ProtocolEntry] = {}
        self._load()

    def __len__(self) -> int:
        return len(self._entries)

    def has(self, protocol_id: str) -> bool:
        return protocol_id in self._entries

    def get(self, protocol_id: str) -> ProtocolEntry:
        return self._entries[protocol_id]

    def all(self) -> tuple[ProtocolEntry, ...]:
        return tuple(self._entries.values())

    def by_tier(self, tier: str) -> tuple[ProtocolEntry, ...]:
        return tuple(e for e in self._entries.values() if e.trust_tier == tier)

    def register(self, entry: ProtocolEntry) -> ProtocolEntry:
        if entry.protocol_id in self._entries:
            raise ValueError(
                f"KnowHowLibrary: protocol {entry.protocol_id!r} already registered"
            )
        stamped = ProtocolEntry(
            protocol_id=entry.protocol_id,
            title=entry.title,
            version=entry.version,
            trust_tier=entry.trust_tier,
            licence=entry.licence,
            body_md=entry.body_md,
            reviewer=entry.reviewer,
            created_ts=entry.created_ts or time.time(),
            extra=dict(entry.extra),
        )
        with self._lock:
            self._entries[stamped.protocol_id] = stamped
            with self._index_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(stamped.to_json(), sort_keys=True))
                fh.write("\n")
        return stamped

    def _load(self) -> None:
        if not self._index_path.exists():
            return
        with self._index_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                entry = ProtocolEntry.from_json(json.loads(line))
                self._entries[entry.protocol_id] = entry


__all__ = ["KnowHowLibrary", "ProtocolEntry"]
