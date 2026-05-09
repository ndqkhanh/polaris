"""Pattern detector over the HIR event log.

Reads ``events.jsonl`` and groups consecutive ``tool_call`` events by
the same loop into ordered tuples. Patterns that repeat ≥
``min_occurrences`` times are returned as :class:`ToolPattern`.

The detector is deliberately simple — Phase 7b's job is to prove the
gate plumbing, not to ship a sophisticated pattern miner. The
detector returns deterministic results so the held-out eval can be
unit-tested.
"""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class ToolPattern:
    """One repeating ordered tool sequence."""

    tools: tuple[str, ...]          # ordered names, e.g. ("lit_search", "lit_fetch")
    occurrences: int = 1
    sample_arguments: tuple[dict, ...] = field(default_factory=tuple)
    """One representative arguments dict per tool position (best-effort)."""


class PatternDetector:
    """Walks one ``events.jsonl`` file and surfaces repeating sequences."""

    def __init__(self, events_path: Path | str) -> None:
        self._path = Path(events_path)

    def patterns(
        self,
        *,
        min_length: int = 2,
        max_length: int = 6,
        min_occurrences: int = 2,
    ) -> tuple[ToolPattern, ...]:
        seqs = list(self._tool_sequences())
        counter: Counter[tuple[str, ...]] = Counter()
        sample_args: dict[tuple[str, ...], tuple[dict, ...]] = {}
        for seq, arg_seq in seqs:
            for n in range(min_length, min(max_length, len(seq)) + 1):
                for i in range(len(seq) - n + 1):
                    sub = tuple(seq[i:i + n])
                    counter[sub] += 1
                    if sub not in sample_args:
                        sample_args[sub] = tuple(arg_seq[i:i + n])
        results = [
            ToolPattern(
                tools=sub,
                occurrences=count,
                sample_arguments=sample_args.get(sub, ()),
            )
            for sub, count in counter.items()
            if count >= min_occurrences
        ]
        # Sort by (length desc, occurrences desc) so the most-specific,
        # most-frequent pattern wins.
        results.sort(key=lambda p: (-len(p.tools), -p.occurrences))
        return tuple(results)

    # --- internal -------------------------------------------------------

    def _tool_sequences(self) -> list[tuple[list[str], list[dict]]]:
        """Group consecutive tool_call events by their loop boundaries."""
        if not self._path.exists():
            return []
        sequences: list[tuple[list[str], list[dict]]] = []
        current_tools: list[str] = []
        current_args: list[dict] = []
        with self._path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                kind = row.get("kind", "")
                if kind == "loop_start":
                    if current_tools:
                        sequences.append((current_tools, current_args))
                    current_tools = []
                    current_args = []
                elif kind == "tool_call":
                    payload = row.get("payload", {})
                    current_tools.append(str(payload.get("tool", "")))
                    current_args.append(dict(payload.get("arguments", {})))
                elif kind == "loop_end":
                    if current_tools:
                        sequences.append((current_tools, current_args))
                    current_tools = []
                    current_args = []
        if current_tools:
            sequences.append((current_tools, current_args))
        return sequences


__all__ = ["PatternDetector", "ToolPattern"]
