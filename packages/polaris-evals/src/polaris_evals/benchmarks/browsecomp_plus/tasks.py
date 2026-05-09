"""BrowseComp-Plus task spec — fixed-corpus QA with graded citations."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class BCPTask:
    """One BrowseComp-Plus task.

    ``gold_doc_ids`` is the human-verified supporting-document set for
    the task; the citation grader scores precision/recall against it.
    """

    task_id: str
    question: str
    expected_answer: str
    gold_doc_ids: tuple[str, ...]
    purpose: str = "eval"
    extra: dict[str, Any] = field(default_factory=dict, compare=False, hash=False)

    def to_json(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "question": self.question,
            "expected_answer": self.expected_answer,
            "gold_doc_ids": list(self.gold_doc_ids),
            "purpose": self.purpose,
            "extra": dict(self.extra),
        }

    @classmethod
    def from_json(cls, row: dict[str, Any]) -> "BCPTask":
        return cls(
            task_id=str(row["task_id"]),
            question=str(row.get("question", "")),
            expected_answer=str(row.get("expected_answer", "")),
            gold_doc_ids=tuple(row.get("gold_doc_ids", []) or ()),
            purpose=str(row.get("purpose", "eval")),
            extra=dict(row.get("extra", {}) or {}),
        )


def load_bcp_tasks(path: Path | str) -> list[BCPTask]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"BCP tasks file not found: {p}")
    out: list[BCPTask] = []
    with p.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            out.append(BCPTask.from_json(json.loads(line)))
    return out


DEFAULT_BCP_FIXTURE: tuple[BCPTask, ...] = (
    BCPTask(
        task_id="bcp-fixture-1",
        question="What is the heartbeat scheduler in Polaris v2.2?",
        expected_answer="CORAL-style cycle scheduler",
        gold_doc_ids=("doc:coral-paper", "doc:polaris-v2.2-plan"),
    ),
    BCPTask(
        task_id="bcp-fixture-2",
        question="Which paper grounds the Polaris triangulation gate?",
        expected_answer="Contradiction-to-Consensus",
        gold_doc_ids=("doc:c2c-paper",),
    ),
)


__all__ = ["BCPTask", "DEFAULT_BCP_FIXTURE", "load_bcp_tasks"]
