"""Cost ledger sidecar — block 15 budget enforcement reads from this.

One JSONL row per model call: model id, family, tokens in/out, cost usd,
tier (fast vs smart). The ledger is append-only and lives next to the
HIR events file.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from threading import Lock


@dataclass(frozen=True)
class CostEntry:
    """One cost row."""

    ts: float
    model_id: str
    family: str
    tier: str
    tokens_in: int
    tokens_out: int
    cost_usd: float
    purpose: str = ""   # e.g. "executor", "reviewer", "subagent:lit-survey"

    def to_json(self) -> str:
        return json.dumps(
            {
                "ts": self.ts,
                "model_id": self.model_id,
                "family": self.family,
                "tier": self.tier,
                "tokens_in": self.tokens_in,
                "tokens_out": self.tokens_out,
                "cost_usd": self.cost_usd,
                "purpose": self.purpose,
            },
            sort_keys=True,
        )


class CostLedger:
    """Append-only per-session cost ledger.

    Construction creates parent dirs but not the file itself; the file is
    created on first append.
    """

    def __init__(self, session_dir: Path | str) -> None:
        self._dir = Path(session_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path = self._dir / "cost.jsonl"
        self._lock = Lock()
        self._entries: list[CostEntry] = []

    @property
    def path(self) -> Path:
        return self._path

    def append(self, entry: CostEntry) -> None:
        with self._lock:
            self._entries.append(entry)
            with self._path.open("a", encoding="utf-8") as f:
                f.write(entry.to_json())
                f.write("\n")

    def total_usd(self) -> float:
        return sum(e.cost_usd for e in self._entries)

    def entries(self) -> tuple[CostEntry, ...]:
        return tuple(self._entries)

    @classmethod
    def load(cls, session_dir: Path | str) -> CostLedger:
        """Replay an existing ledger from disk for inspection."""
        ledger = cls(session_dir)
        if not ledger._path.exists():
            return ledger
        with ledger._path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                ledger._entries.append(CostEntry(**row))
        return ledger


__all__ = ["CostEntry", "CostLedger"]
