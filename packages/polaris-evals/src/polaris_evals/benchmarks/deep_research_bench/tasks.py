"""Task spec for Deep Research Bench (P31).

Tasks are loaded from a JSONL file with one task per line, or an
in-memory fixture for hermetic tests. Each task carries its field
category - RACE's dynamic-weight rubric uses the category to choose
the rubric weights at scoring time.
"""
from __future__ import annotations

import enum
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class TaskFieldCategory(str, enum.Enum):
    CS_ML = "cs_ml"
    BIOMED = "biomed"
    PHYSICS = "physics"
    MATH = "math"
    SOCIAL = "social"
    ENGINEERING = "engineering"
    HUMANITIES = "humanities"
    OTHER = "other"


@dataclass(frozen=True)
class Task:
    """One DRB task spec."""

    task_id: str
    field_category: TaskFieldCategory
    prompt: str
    ground_truth_keywords: tuple[str, ...] = ()
    expected_min_citations: int = 5
    purpose: str = "eval"
    extra: dict[str, Any] = field(default_factory=dict, compare=False, hash=False)

    def to_json(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "field_category": self.field_category.value,
            "prompt": self.prompt,
            "ground_truth_keywords": list(self.ground_truth_keywords),
            "expected_min_citations": self.expected_min_citations,
            "purpose": self.purpose,
            "extra": dict(self.extra),
        }

    @classmethod
    def from_json(cls, row: dict[str, Any]) -> "Task":
        return cls(
            task_id=str(row["task_id"]),
            field_category=_coerce_category(row.get("field_category", "other")),
            prompt=str(row.get("prompt", "")),
            ground_truth_keywords=tuple(row.get("ground_truth_keywords", []) or ()),
            expected_min_citations=int(row.get("expected_min_citations", 5)),
            purpose=str(row.get("purpose", "eval")),
            extra=dict(row.get("extra", {}) or {}),
        )


def _coerce_category(value: Any) -> TaskFieldCategory:
    try:
        return TaskFieldCategory(str(value))
    except ValueError:
        return TaskFieldCategory.OTHER


def load_tasks(path: Path | str) -> list[Task]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"DRB tasks file not found: {p}")
    out: list[Task] = []
    with p.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            out.append(Task.from_json(json.loads(line)))
    return out


_FIXTURE_PROMPTS = {
    TaskFieldCategory.CS_ML: "Survey cross-family adversarial review in research agents.",
    TaskFieldCategory.BIOMED: "Summarise AI-driven nanobody design for spike-protein binding.",
    TaskFieldCategory.MATH: "Explain how Lean tactics evolve under failure-driven extraction.",
    TaskFieldCategory.SOCIAL: "Review the literature on AI cite-bot retraction-awareness gaps.",
    TaskFieldCategory.ENGINEERING: "Compare durable-execution substrates for long-horizon agents.",
}

_FIXTURE_KEYWORDS = {
    TaskFieldCategory.CS_ML: ("cross-family", "adversarial", "review", "tournament", "elo"),
    TaskFieldCategory.BIOMED: ("nanobody", "spike", "alphafold", "rosetta", "binding"),
    TaskFieldCategory.MATH: ("lean", "tactic", "lats", "proof", "verifier"),
    TaskFieldCategory.SOCIAL: ("retraction", "citation", "audit", "jmir", "ai-tool"),
    TaskFieldCategory.ENGINEERING: ("temporal", "durable", "queue", "retry", "scheduler"),
}

DEFAULT_FIXTURE_TASKS: tuple[Task, ...] = tuple(
    Task(
        task_id=f"drb-fixture-{cat.value}-1",
        field_category=cat,
        prompt=_FIXTURE_PROMPTS[cat],
        ground_truth_keywords=_FIXTURE_KEYWORDS[cat],
        expected_min_citations=5,
    )
    for cat in (
        TaskFieldCategory.CS_ML,
        TaskFieldCategory.BIOMED,
        TaskFieldCategory.MATH,
        TaskFieldCategory.SOCIAL,
        TaskFieldCategory.ENGINEERING,
    )
)


__all__ = [
    "DEFAULT_FIXTURE_TASKS",
    "Task",
    "TaskFieldCategory",
    "load_tasks",
]
