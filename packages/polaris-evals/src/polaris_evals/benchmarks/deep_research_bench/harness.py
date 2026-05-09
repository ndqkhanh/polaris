"""Top-level DRB harness — wraps the runner with persistence + summary.

Per-task scores are written to ``<root>/drb/<run_id>/<task_id>.json``
plus a ``run_summary.json`` aggregating mean / max / min RACE and FACT
scores.
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable

from .runner import TaskScore, WorkflowFn, run_deep_research_bench
from .tasks import Task, TaskFieldCategory


@dataclass(frozen=True)
class RunSummary:
    """Aggregated outcome of one DRB run."""

    run_id: str
    n_tasks: int
    mean_race: float
    mean_fact: float
    by_field: dict[str, float]                  # field_category -> mean overall RACE
    started_ts: float
    finished_ts: float
    output_dir: Path = field(default=Path("."))

    def to_json(self) -> dict:
        return {
            "run_id": self.run_id,
            "n_tasks": self.n_tasks,
            "mean_race": self.mean_race,
            "mean_fact": self.mean_fact,
            "by_field": dict(self.by_field),
            "started_ts": self.started_ts,
            "finished_ts": self.finished_ts,
            "output_dir": str(self.output_dir),
        }


@dataclass
class DeepResearchHarness:
    """High-level runner: persist per-task and aggregate."""

    output_root: Path

    def __post_init__(self) -> None:
        self.output_root = Path(self.output_root)
        self.output_root.mkdir(parents=True, exist_ok=True)

    def run(
        self,
        tasks: Iterable[Task],
        workflow: WorkflowFn,
        *,
        run_id: str | None = None,
    ) -> RunSummary:
        run_id = run_id or _default_run_id()
        run_dir = self.output_root / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        started = time.time()
        tasks_list = list(tasks)
        scores = run_deep_research_bench(tasks_list, workflow)
        for score in scores:
            out_file = run_dir / f"{score.task.task_id}.json"
            out_file.write_text(
                json.dumps(_score_to_json(score), sort_keys=True, indent=2),
                encoding="utf-8",
            )
        finished = time.time()
        summary = _aggregate(scores, run_id=run_id, started=started,
                             finished=finished, output_dir=run_dir)
        (run_dir / "run_summary.json").write_text(
            json.dumps(summary.to_json(), sort_keys=True, indent=2),
            encoding="utf-8",
        )
        return summary


def _aggregate(scores: list[TaskScore], *, run_id: str, started: float,
               finished: float, output_dir: Path) -> RunSummary:
    if not scores:
        return RunSummary(
            run_id=run_id, n_tasks=0, mean_race=0.0, mean_fact=0.0,
            by_field={}, started_ts=started, finished_ts=finished,
            output_dir=output_dir,
        )
    mean_race = sum(s.race.overall for s in scores) / len(scores)
    mean_fact = sum(s.fact.overall for s in scores) / len(scores)
    by_field: dict[str, list[float]] = {}
    for s in scores:
        by_field.setdefault(s.task.field_category.value, []).append(s.race.overall)
    by_field_mean = {k: sum(v) / len(v) for k, v in by_field.items()}
    return RunSummary(
        run_id=run_id, n_tasks=len(scores), mean_race=mean_race,
        mean_fact=mean_fact, by_field=by_field_mean,
        started_ts=started, finished_ts=finished, output_dir=output_dir,
    )


def _score_to_json(score: TaskScore) -> dict:
    return {
        "task_id": score.task.task_id,
        "field_category": score.task.field_category.value,
        "race": {
            "insightfulness": score.race.insightfulness,
            "depth": score.race.depth,
            "structure": score.race.structure,
            "breadth": score.race.breadth,
            "weights": list(score.race.weights),
            "overall": score.race.overall,
        },
        "fact": {
            "faithfulness": score.fact.faithfulness,
            "tier_quality": score.fact.tier_quality,
            "overall": score.fact.overall,
            "citation_count": score.fact.citation_count,
        },
    }


def _default_run_id() -> str:
    return time.strftime("%Y%m%dT%H%M%S")


__all__ = ["DeepResearchHarness", "RunSummary"]
