"""BrowseComp-Plus top-level harness."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .runner import BCPTaskScore, run_browsecomp_plus
from .tasks import BCPTask


@dataclass(frozen=True)
class BCPRunSummary:
    run_id: str
    n_tasks: int
    mean_f1: float
    mean_overall: float
    answer_match_rate: float
    output_dir: Path = field(default=Path("."))

    def to_json(self) -> dict:
        return {
            "run_id": self.run_id,
            "n_tasks": self.n_tasks,
            "mean_f1": self.mean_f1,
            "mean_overall": self.mean_overall,
            "answer_match_rate": self.answer_match_rate,
            "output_dir": str(self.output_dir),
        }


@dataclass
class BCPHarness:
    output_root: Path

    def __post_init__(self) -> None:
        self.output_root = Path(self.output_root)
        self.output_root.mkdir(parents=True, exist_ok=True)

    def run(
        self,
        tasks: Iterable[BCPTask],
        workflow,
        *,
        run_id: str | None = None,
    ) -> BCPRunSummary:
        run_id = run_id or time.strftime("%Y%m%dT%H%M%S")
        run_dir = self.output_root / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        scores = run_browsecomp_plus(tasks, workflow)
        for s in scores:
            (run_dir / f"{s.task.task_id}.json").write_text(
                json.dumps({
                    "task_id": s.task.task_id,
                    "precision": s.grade.precision,
                    "recall": s.grade.recall,
                    "f1": s.grade.f1,
                    "answer_match": s.grade.answer_match,
                    "overall": s.grade.overall,
                }, sort_keys=True, indent=2),
                encoding="utf-8",
            )
        if scores:
            mean_f1 = sum(s.grade.f1 for s in scores) / len(scores)
            mean_overall = sum(s.grade.overall for s in scores) / len(scores)
            match_rate = sum(1 for s in scores if s.grade.answer_match) / len(scores)
        else:
            mean_f1 = mean_overall = match_rate = 0.0
        summary = BCPRunSummary(
            run_id=run_id, n_tasks=len(scores), mean_f1=mean_f1,
            mean_overall=mean_overall, answer_match_rate=match_rate,
            output_dir=run_dir,
        )
        (run_dir / "run_summary.json").write_text(
            json.dumps(summary.to_json(), sort_keys=True, indent=2),
            encoding="utf-8",
        )
        return summary


__all__ = ["BCPHarness", "BCPRunSummary"]
