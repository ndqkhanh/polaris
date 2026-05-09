"""AstaBench task spec + 11-sub-bench taxonomy."""
from __future__ import annotations

import enum
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class AstaSubBench(str, enum.Enum):
    """The 11 AstaBench sub-benchmarks (Ai2 taxonomy)."""

    LIT_UNDERSTANDING_SCHOLARQA = "lit_scholarqa"
    LIT_UNDERSTANDING_TLDR = "lit_tldr"
    LIT_UNDERSTANDING_SUMMARY = "lit_summary"
    CODE_EXECUTION_SCRIPT = "code_script"
    CODE_EXECUTION_NOTEBOOK = "code_notebook"
    DATA_ANALYSIS_TABULAR = "data_tabular"
    DATA_ANALYSIS_TIME_SERIES = "data_time_series"
    DATA_ANALYSIS_EXPLORATORY = "data_eda"
    DISCOVERY_HYPOTHESIS = "discovery_hypothesis"
    DISCOVERY_EXPERIMENT = "discovery_experiment"
    DISCOVERY_E2E = "discovery_e2e"


@dataclass(frozen=True)
class AstaTask:
    """One AstaBench task."""

    task_id: str
    sub_bench: AstaSubBench
    prompt: str
    expected_keywords: tuple[str, ...] = ()
    expected_min_citations: int = 3
    purpose: str = "eval"
    extra: dict[str, Any] = field(default_factory=dict, compare=False, hash=False)

    def to_json(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "sub_bench": self.sub_bench.value,
            "prompt": self.prompt,
            "expected_keywords": list(self.expected_keywords),
            "expected_min_citations": self.expected_min_citations,
            "purpose": self.purpose,
            "extra": dict(self.extra),
        }

    @classmethod
    def from_json(cls, row: dict[str, Any]) -> "AstaTask":
        return cls(
            task_id=str(row["task_id"]),
            sub_bench=AstaSubBench(str(row.get("sub_bench"))),
            prompt=str(row.get("prompt", "")),
            expected_keywords=tuple(row.get("expected_keywords", []) or ()),
            expected_min_citations=int(row.get("expected_min_citations", 3)),
            purpose=str(row.get("purpose", "eval")),
            extra=dict(row.get("extra", {}) or {}),
        )


def load_asta_tasks(path: Path | str, *, sub_bench: AstaSubBench | None = None) -> list[AstaTask]:
    """Load tasks from JSONL; optionally filter by sub_bench."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"AstaBench tasks file not found: {p}")
    out: list[AstaTask] = []
    with p.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            task = AstaTask.from_json(json.loads(line))
            if sub_bench is None or task.sub_bench is sub_bench:
                out.append(task)
    return out


# Hermetic fixture — one task per category, three categories.
DEFAULT_ASTA_FIXTURE: tuple[AstaTask, ...] = (
    AstaTask(
        task_id="asta-fixture-lit-1",
        sub_bench=AstaSubBench.LIT_UNDERSTANDING_SCHOLARQA,
        prompt="What is the role of cross-family review in research-agent design?",
        expected_keywords=("cross-family", "review", "adversarial"),
    ),
    AstaTask(
        task_id="asta-fixture-data-1",
        sub_bench=AstaSubBench.DATA_ANALYSIS_TABULAR,
        prompt="Identify the dominant trust-tier across federated sources.",
        expected_keywords=("trust", "tier", "federation"),
    ),
    AstaTask(
        task_id="asta-fixture-discover-1",
        sub_bench=AstaSubBench.DISCOVERY_HYPOTHESIS,
        prompt="Propose a hypothesis explaining low-citation results.",
        expected_keywords=("hypothesis", "citation", "low"),
    ),
)


__all__ = [
    "AstaSubBench",
    "AstaTask",
    "DEFAULT_ASTA_FIXTURE",
    "load_asta_tasks",
]
