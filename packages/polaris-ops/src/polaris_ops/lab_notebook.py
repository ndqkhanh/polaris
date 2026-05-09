"""Lab notebook — one entry per ML / experimental run.

Layout under ``<program_dir>/lab_notebook/``:

    runs.jsonl       — one JSON row per run, append-only
    runs/<run_id>/   — per-run artefacts directory (caller-managed)

Each entry records: who, what, when, recipe (hyperparams + dataset +
code commit), measured metrics, artefact hash. Reproducibility ledger
(block 12) reads from this file.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any


def _hash(payload: Any) -> str:
    """Deterministic SHA-256 of a JSON-serialisable payload."""
    blob = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return "sha256:" + hashlib.sha256(blob).hexdigest()[:16]


@dataclass(frozen=True)
class RunRecord:
    """One reproducibility-grade record for an experimental run."""

    run_id: str
    started_ts: float
    ended_ts: float | None
    recipe: dict[str, Any] = field(default_factory=dict)
    metrics: dict[str, float] = field(default_factory=dict)
    artefact_hashes: dict[str, str] = field(default_factory=dict)
    code_commit: str = ""
    notes: str = ""

    @property
    def recipe_hash(self) -> str:
        return _hash(self.recipe)


@dataclass
class LabNotebookEntry:
    """One full notebook entry: a record + a free-text summary block."""

    record: RunRecord
    summary: str = ""


class LabNotebook:
    """Append-only JSONL notebook with in-memory replay."""

    def __init__(self, program_dir: Path | str) -> None:
        self._dir = Path(program_dir) / "lab_notebook"
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path = self._dir / "runs.jsonl"
        self._entries: dict[str, LabNotebookEntry] = {}
        self._lock = Lock()
        self._load()

    @property
    def path(self) -> Path:
        return self._path

    def open_run(
        self,
        run_id: str,
        recipe: dict[str, Any],
        *,
        code_commit: str = "",
        notes: str = "",
    ) -> RunRecord:
        if run_id in self._entries:
            raise ValueError(f"run {run_id!r} already opened")
        record = RunRecord(
            run_id=run_id,
            started_ts=time.time(),
            ended_ts=None,
            recipe=dict(recipe),
            code_commit=code_commit,
            notes=notes,
        )
        self._persist(LabNotebookEntry(record=record), op="open")
        return record

    def close_run(
        self,
        run_id: str,
        *,
        metrics: dict[str, float] | None = None,
        artefact_hashes: dict[str, str] | None = None,
        summary: str = "",
    ) -> LabNotebookEntry:
        if run_id not in self._entries:
            raise KeyError(f"unknown run {run_id!r}")
        prev = self._entries[run_id].record
        record = RunRecord(
            run_id=prev.run_id,
            started_ts=prev.started_ts,
            ended_ts=time.time(),
            recipe=dict(prev.recipe),
            metrics=dict(metrics or {}),
            artefact_hashes=dict(artefact_hashes or {}),
            code_commit=prev.code_commit,
            notes=prev.notes,
        )
        entry = LabNotebookEntry(record=record, summary=summary)
        self._persist(entry, op="close")
        return entry

    def get(self, run_id: str) -> LabNotebookEntry:
        return self._entries[run_id]

    def has(self, run_id: str) -> bool:
        return run_id in self._entries

    def all(self) -> tuple[LabNotebookEntry, ...]:
        return tuple(self._entries.values())

    def __len__(self) -> int:
        return len(self._entries)

    def metrics_for(self, run_id: str) -> dict[str, float]:
        entry = self.get(run_id)
        return dict(entry.record.metrics)

    # --- internal -------------------------------------------------------

    def _persist(self, entry: LabNotebookEntry, *, op: str) -> None:
        with self._lock:
            self._entries[entry.record.run_id] = entry
            row = {
                "_op": op,
                "run_id": entry.record.run_id,
                "started_ts": entry.record.started_ts,
                "ended_ts": entry.record.ended_ts,
                "recipe": dict(entry.record.recipe),
                "recipe_hash": entry.record.recipe_hash,
                "metrics": dict(entry.record.metrics),
                "artefact_hashes": dict(entry.record.artefact_hashes),
                "code_commit": entry.record.code_commit,
                "notes": entry.record.notes,
                "summary": entry.summary,
            }
            with self._path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, sort_keys=True))
                f.write("\n")

    def _load(self) -> None:
        if not self._path.exists():
            return
        with self._path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                row.pop("_op", None)
                row.pop("recipe_hash", None)
                summary = row.pop("summary", "")
                record = RunRecord(
                    run_id=row["run_id"],
                    started_ts=float(row["started_ts"]),
                    ended_ts=(
                        float(row["ended_ts"])
                        if row.get("ended_ts") is not None
                        else None
                    ),
                    recipe=dict(row.get("recipe", {})),
                    metrics=dict(row.get("metrics", {})),
                    artefact_hashes=dict(row.get("artefact_hashes", {})),
                    code_commit=str(row.get("code_commit", "")),
                    notes=str(row.get("notes", "")),
                )
                self._entries[record.run_id] = LabNotebookEntry(
                    record=record, summary=summary
                )


__all__ = ["LabNotebook", "LabNotebookEntry", "RunRecord"]
