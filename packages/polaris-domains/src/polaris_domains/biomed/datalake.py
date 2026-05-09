"""Biomed datalake registry (v2.4 P41).

[snap-stanford/Biomni](https://github.com/snap-stanford/Biomni) ships a
~11GB datalake bundled with the agent — the template Polaris's biomed
shell mirrors. This module ships the *registry* (per-source paths +
metadata + PHI gate-on-refresh); actual datalake content is
operator-supplied.

Bright-line: ``BL-DATALAKE-PHI`` — every datalake entry passes
:class:`PHIGate` before retrieval. Refresh re-runs the gate, so a
dataset re-uploaded with new PHI is caught at the next refresh.
"""
from __future__ import annotations

import enum
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any


_BRIGHT_LINE_PHI: str = "BL-DATALAKE-PHI"


class DatalakeKind(str, enum.Enum):
    """Closed taxonomy of datalake entry kinds (Biomni mirror)."""

    SEQUENCE = "sequence"               # genomic / proteomic sequence data
    STRUCTURE = "structure"             # PDB / AlphaFold structures
    EXPRESSION = "expression"           # RNA-seq / microarray
    CLINICAL = "clinical"               # clinical trial / cohort
    PROTOCOL = "protocol"               # wet-lab protocol
    LITERATURE = "literature"           # paper / abstract corpus


@dataclass(frozen=True)
class DatalakeEntry:
    """One registered datalake entry."""

    entry_id: str
    kind: DatalakeKind
    path: Path
    contains_phi: bool = False
    deidentified: bool = False
    licence: str = ""
    description: str = ""
    refreshed_ts: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict, compare=False)

    def to_json(self) -> dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "kind": self.kind.value,
            "path": str(self.path),
            "contains_phi": self.contains_phi,
            "deidentified": self.deidentified,
            "licence": self.licence,
            "description": self.description,
            "refreshed_ts": self.refreshed_ts,
            "extra": dict(self.extra),
        }

    @classmethod
    def from_json(cls, row: dict[str, Any]) -> "DatalakeEntry":
        return cls(
            entry_id=str(row["entry_id"]),
            kind=DatalakeKind(row["kind"]),
            path=Path(row["path"]),
            contains_phi=bool(row.get("contains_phi", False)),
            deidentified=bool(row.get("deidentified", False)),
            licence=str(row.get("licence", "")),
            description=str(row.get("description", "")),
            refreshed_ts=float(row.get("refreshed_ts", 0.0)),
            extra=dict(row.get("extra", {}) or {}),
        )


class DatalakePHIError(RuntimeError):
    """Raised when a datalake entry fails the PHI gate at register/refresh."""


class DatalakeRegistry:
    """File-backed registry of datalake entries; PHI-gated at every write."""

    def __init__(self, root: Path | str, *, gate=None) -> None:
        self._root = Path(root)
        self._root.mkdir(parents=True, exist_ok=True)
        self._index_path = self._root / "datalake.jsonl"
        self._lock = Lock()
        self._entries: dict[str, DatalakeEntry] = {}
        # Lazy import to avoid circular dep at module load.
        if gate is None:
            from polaris_domains.biomed import PHIGate
            gate = PHIGate()
        self._gate = gate
        self._load()

    @property
    def root(self) -> Path:
        return self._root

    def __len__(self) -> int:
        return len(self._entries)

    def has(self, entry_id: str) -> bool:
        return entry_id in self._entries

    def get(self, entry_id: str) -> DatalakeEntry:
        return self._entries[entry_id]

    def all(self, *, kind: DatalakeKind | None = None) -> tuple[DatalakeEntry, ...]:
        if kind is None:
            return tuple(self._entries.values())
        return tuple(e for e in self._entries.values() if e.kind is kind)

    def register(self, entry: DatalakeEntry) -> DatalakeEntry:
        """Add an entry; raises ``DatalakePHIError`` on PHI gate trip."""
        self._enforce_phi(entry)
        stamped = DatalakeEntry(
            entry_id=entry.entry_id,
            kind=entry.kind,
            path=entry.path,
            contains_phi=entry.contains_phi,
            deidentified=entry.deidentified,
            licence=entry.licence,
            description=entry.description,
            refreshed_ts=time.time(),
            extra=dict(entry.extra),
        )
        with self._lock:
            self._entries[stamped.entry_id] = stamped
            with self._index_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(stamped.to_json(), sort_keys=True))
                fh.write("\n")
        return stamped

    def refresh(self, entry_id: str) -> DatalakeEntry:
        """Re-run the PHI gate on a registered entry; update timestamp."""
        if entry_id not in self._entries:
            raise KeyError(f"DatalakeRegistry: no entry {entry_id!r}")
        entry = self._entries[entry_id]
        self._enforce_phi(entry)
        refreshed = DatalakeEntry(
            entry_id=entry.entry_id,
            kind=entry.kind,
            path=entry.path,
            contains_phi=entry.contains_phi,
            deidentified=entry.deidentified,
            licence=entry.licence,
            description=entry.description,
            refreshed_ts=time.time(),
            extra=dict(entry.extra),
        )
        with self._lock:
            self._entries[entry_id] = refreshed
            with self._index_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(refreshed.to_json(), sort_keys=True))
                fh.write("\n")
        return refreshed

    def _enforce_phi(self, entry: DatalakeEntry) -> None:
        check = self._gate.evaluate({
            "contains_phi": entry.contains_phi,
            "deidentified": entry.deidentified,
        })
        if check.verdict.value == "block":
            raise DatalakePHIError(
                f"{_BRIGHT_LINE_PHI}: entry {entry.entry_id!r} blocked "
                f"by PHI gate: {check.rationale}"
            )

    def _load(self) -> None:
        if not self._index_path.exists():
            return
        with self._index_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                entry = DatalakeEntry.from_json(json.loads(line))
                self._entries[entry.entry_id] = entry


__all__ = [
    "DatalakeEntry",
    "DatalakeKind",
    "DatalakePHIError",
    "DatalakeRegistry",
]
