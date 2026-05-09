"""JSONL-backed Reasoning Bank.

Each entry is keyed by a stable ``id`` (caller-supplied or hashed from
trigger+heuristic). The bank de-dupes by id: re-adding the same id with
``add()`` raises; updates go through ``record_outcome()``.

Score arithmetic uses a simple positive-negative running sum:

    score = positive_signals - negative_signals

Truncated to ``[-100, 100]`` so a single very-active entry can't dominate
ranking forever. ``top_n`` returns highest-scored entries first.
"""
from __future__ import annotations

import json
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock


@dataclass
class ReasoningEntry:
    """One heuristic + its track record."""

    id: str
    trigger: str           # human-readable: "lit-survey for new domain"
    heuristic: str         # human-readable: "always pull review papers first"
    rationale: str = ""    # why this works (short)
    score: int = 0         # integer in [-100, 100]
    positive_signals: int = 0
    negative_signals: int = 0
    tags: list[str] = field(default_factory=list)
    created_ts: float = 0.0
    updated_ts: float = 0.0

    def to_json(self) -> dict:
        return {
            "id": self.id,
            "trigger": self.trigger,
            "heuristic": self.heuristic,
            "rationale": self.rationale,
            "score": self.score,
            "positive_signals": self.positive_signals,
            "negative_signals": self.negative_signals,
            "tags": list(self.tags),
            "created_ts": self.created_ts,
            "updated_ts": self.updated_ts,
        }

    @classmethod
    def from_json(cls, row: dict) -> ReasoningEntry:
        return cls(
            id=row["id"],
            trigger=row["trigger"],
            heuristic=row["heuristic"],
            rationale=row.get("rationale", ""),
            score=int(row.get("score", 0)),
            positive_signals=int(row.get("positive_signals", 0)),
            negative_signals=int(row.get("negative_signals", 0)),
            tags=[str(t) for t in row.get("tags", [])],
            created_ts=float(row.get("created_ts", 0.0)),
            updated_ts=float(row.get("updated_ts", 0.0)),
        )


class ReasoningBank:
    """Append-only JSONL store; the latest row per id wins."""

    SCORE_CAP: int = 100

    def __init__(self, program_dir: Path | str) -> None:
        self._dir = Path(program_dir) / "reasoning_bank"
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path = self._dir / "entries.jsonl"
        self._entries: dict[str, ReasoningEntry] = {}
        self._lock = Lock()
        self._load()

    @property
    def path(self) -> Path:
        return self._path

    def add(
        self,
        entry_id: str,
        trigger: str,
        heuristic: str,
        *,
        rationale: str = "",
        tags: Iterable[str] | None = None,
    ) -> ReasoningEntry:
        if entry_id in self._entries:
            raise ValueError(f"reasoning entry {entry_id!r} already exists")
        now = time.time()
        entry = ReasoningEntry(
            id=entry_id,
            trigger=trigger,
            heuristic=heuristic,
            rationale=rationale,
            tags=list(tags or []),
            created_ts=now,
            updated_ts=now,
        )
        self._persist(entry)
        return entry

    def get(self, entry_id: str) -> ReasoningEntry:
        return self._entries[entry_id]

    def has(self, entry_id: str) -> bool:
        return entry_id in self._entries

    def all(self) -> tuple[ReasoningEntry, ...]:
        return tuple(self._entries.values())

    def record_outcome(self, entry_id: str, *, success: bool) -> ReasoningEntry:
        if entry_id not in self._entries:
            raise KeyError(f"unknown reasoning entry {entry_id!r}")
        prev = self._entries[entry_id]
        positive = prev.positive_signals + (1 if success else 0)
        negative = prev.negative_signals + (0 if success else 1)
        score = max(-self.SCORE_CAP, min(self.SCORE_CAP, positive - negative))
        updated = ReasoningEntry(
            id=prev.id,
            trigger=prev.trigger,
            heuristic=prev.heuristic,
            rationale=prev.rationale,
            score=score,
            positive_signals=positive,
            negative_signals=negative,
            tags=list(prev.tags),
            created_ts=prev.created_ts,
            updated_ts=time.time(),
        )
        self._persist(updated)
        return updated

    def top_n(self, n: int = 10, *, tag: str | None = None) -> tuple[ReasoningEntry, ...]:
        candidates: list[ReasoningEntry] = list(self._entries.values())
        if tag is not None:
            candidates = [e for e in candidates if tag in e.tags]
        candidates.sort(key=lambda e: (-e.score, -e.updated_ts))
        return tuple(candidates[:n])

    # --- internal -------------------------------------------------------

    def _persist(self, entry: ReasoningEntry) -> None:
        with self._lock:
            self._entries[entry.id] = entry
            with self._path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry.to_json(), sort_keys=True))
                f.write("\n")

    def _load(self) -> None:
        if not self._path.exists():
            return
        with self._path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                entry = ReasoningEntry.from_json(json.loads(line))
                self._entries[entry.id] = entry


__all__ = ["ReasoningBank", "ReasoningEntry"]
