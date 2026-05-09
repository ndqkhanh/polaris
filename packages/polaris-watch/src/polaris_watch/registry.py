"""Per-program watch-list registry — JSONL on disk.

A :class:`WatchEntry` is one (target_kind, args, last_polled) tuple.
The registry is intentionally simple: append to add, mark to disable.
There is no edit — to change a watch you disable the old entry and
add a new one. This keeps the file append-mostly and grep-friendly.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any


@dataclass
class WatchEntry:
    target_kind: str            # e.g. "arxiv_topic" / "rss_feed"
    target_args: dict[str, Any]
    program_id: str
    enabled: bool = True
    last_polled: float = 0.0
    seen_ids: list[str] | None = None

    def to_json(self) -> dict[str, Any]:
        return {
            "target_kind": self.target_kind,
            "target_args": self.target_args,
            "program_id": self.program_id,
            "enabled": self.enabled,
            "last_polled": self.last_polled,
            "seen_ids": list(self.seen_ids or ()),
        }

    @classmethod
    def from_json(cls, row: dict[str, Any]) -> WatchEntry:
        return cls(
            target_kind=str(row["target_kind"]),
            target_args=dict(row.get("target_args") or {}),
            program_id=str(row.get("program_id", "")),
            enabled=bool(row.get("enabled", True)),
            last_polled=float(row.get("last_polled", 0.0)),
            seen_ids=list(row.get("seen_ids") or ()),
        )


class WatchRegistry:
    """JSONL-backed watch registry, scoped per program."""

    def __init__(self, program_dir: Path | str) -> None:
        self._dir = Path(program_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path = self._dir / "watch.jsonl"
        self._lock = Lock()
        self._entries: list[WatchEntry] = []
        self._load()

    @property
    def path(self) -> Path:
        return self._path

    def add(
        self,
        *,
        target_kind: str,
        target_args: dict[str, Any],
        program_id: str,
    ) -> WatchEntry:
        entry = WatchEntry(
            target_kind=target_kind,
            target_args=dict(target_args),
            program_id=program_id,
        )
        with self._lock:
            self._entries.append(entry)
            self._write_all()
        return entry

    def disable(self, index: int) -> None:
        with self._lock:
            if 0 <= index < len(self._entries):
                self._entries[index].enabled = False
                self._write_all()

    def all(self) -> tuple[WatchEntry, ...]:
        return tuple(self._entries)

    def enabled(self) -> tuple[WatchEntry, ...]:
        return tuple(e for e in self._entries if e.enabled)

    def mark_polled(self, entry: WatchEntry, *, new_seen: list[str]) -> None:
        with self._lock:
            entry.last_polled = time.time()
            seen = list(entry.seen_ids or ())
            seen.extend(s for s in new_seen if s not in seen)
            # Cap retained ids; we only need a recent dedup window.
            entry.seen_ids = seen[-2000:]
            self._write_all()

    def _load(self) -> None:
        if not self._path.exists():
            return
        with self._path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                self._entries.append(WatchEntry.from_json(json.loads(line)))

    def _write_all(self) -> None:
        # JSONL rewrite — small file (one program's watches).
        tmp = self._path.with_suffix(".jsonl.tmp")
        with tmp.open("w", encoding="utf-8") as fh:
            for e in self._entries:
                fh.write(json.dumps(e.to_json(), sort_keys=True))
                fh.write("\n")
        tmp.replace(self._path)


__all__ = ["WatchEntry", "WatchRegistry"]
