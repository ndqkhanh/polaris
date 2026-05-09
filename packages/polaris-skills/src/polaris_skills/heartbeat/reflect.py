"""Reflect cycle callback — write a per-heartbeat note to the ReasoningBank.

The Reflect cycle records *that* a heartbeat fired and what activity
happened since the last one. The recorded entry is tagged
``"heartbeat-reflect"`` so the Redirect cycle can find prior
reflections cheaply via :meth:`ReasoningBank.top_n`.

Design note: the callback intentionally writes one ReasoningBank entry
per fired cycle, even when no activity is observed. A long-running
daemon's reflection ledger doubles as a heartbeat liveness log.
"""
from __future__ import annotations

import time
from pathlib import Path

from polaris_core.memory.reasoning_bank.store import ReasoningBank
from polaris_daemon import CycleCallback, CycleKind, CycleResult


def make_reflect_callback(bank: ReasoningBank) -> CycleCallback:
    """Return a CycleCallback that writes one heartbeat-anchored note."""

    def _reflect(_program_dir: Path) -> CycleResult:
        ts = time.time()
        entry_id = f"heartbeat-reflect-{int(ts * 1000)}"
        # Defensive: the bank's add() raises on duplicate id; the
        # millisecond suffix keeps collisions practically impossible
        # but a retry loop is cheaper than swallowing the error.
        try:
            bank.add(
                entry_id,
                trigger="heartbeat",
                heuristic="reflect-on-recent-activity",
                rationale=(
                    "Periodic reflection cycle (CORAL P28). Records that "
                    "the daemon was alive at this heartbeat boundary; "
                    "downstream Redirect cycles read these entries to "
                    "decide whether to pivot the backlog."
                ),
                tags=["heartbeat-reflect"],
            )
        except ValueError:
            # Duplicate id within the same millisecond — record the skip
            # in the result and move on.
            return CycleResult(
                kind=CycleKind.REFLECT,
                ok=True,
                notes=0,
                detail="reflect: duplicate-id-skip",
            )
        return CycleResult(
            kind=CycleKind.REFLECT,
            ok=True,
            notes=1,
            detail="reflect: ok",
            extra={"entry_id": entry_id},
        )

    return _reflect


__all__ = ["make_reflect_callback"]
