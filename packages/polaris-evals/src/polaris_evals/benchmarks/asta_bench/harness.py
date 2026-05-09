"""AstaBench top-level harness — runs across one or more sub-benches."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .cost_metric import CostMeter, CostReport
from .runner import AstaTaskScore, run_asta_bench
from .tasks import AstaSubBench, AstaTask


@dataclass(frozen=True)
class AstaRunSummary:
    """Aggregated outcome of one AstaBench run."""

    run_id: str
    sub_bench: str
    n_tasks: int
    mean_score: float
    cost: CostReport
    output_dir: Path = field(default=Path("."))

    def to_json(self) -> dict:
        return {
            "run_id": self.run_id,
            "sub_bench": self.sub_bench,
            "n_tasks": self.n_tasks,
            "mean_score": self.mean_score,
            "wall_seconds": self.cost.wall_seconds,
            "usd_total": self.cost.usd_total,
            "tasks_per_second": self.cost.tasks_per_second,
            "tasks_per_dollar": self.cost.tasks_per_dollar,
            "output_dir": str(self.output_dir),
        }


@dataclass
class AstaHarness:
    output_root: Path

    def __post_init__(self) -> None:
        self.output_root = Path(self.output_root)
        self.output_root.mkdir(parents=True, exist_ok=True)

    def run(
        self,
        tasks: Iterable[AstaTask],
        workflow,
        *,
        run_id: str | None = None,
        sub_bench: AstaSubBench | None = None,
        cost_per_task_usd: float = 0.0,
    ) -> AstaRunSummary:
        run_id = run_id or time.strftime("%Y%m%dT%H%M%S")
        run_dir = self.output_root / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        meter = CostMeter()
        meter.start()
        scores = run_asta_bench(
            tasks, workflow,
            cost_meter=meter, cost_per_task_usd=cost_per_task_usd,
        )
        for s in scores:
            (run_dir / f"{s.task.task_id}.json").write_text(
                json.dumps({
                    "task_id": s.task.task_id,
                    "sub_bench": s.task.sub_bench.value,
                    "score": s.score,
                    "citation_count": s.citation_count,
                    "usd_cost": s.usd_cost,
                }, sort_keys=True, indent=2),
                encoding="utf-8",
            )
        cost = meter.report()
        mean = sum(s.score for s in scores) / len(scores) if scores else 0.0
        summary = AstaRunSummary(
            run_id=run_id,
            sub_bench=(sub_bench.value if sub_bench else "all"),
            n_tasks=len(scores),
            mean_score=mean,
            cost=cost,
            output_dir=run_dir,
        )
        (run_dir / "run_summary.json").write_text(
            json.dumps(summary.to_json(), sort_keys=True, indent=2),
            encoding="utf-8",
        )
        return summary


__all__ = ["AstaHarness", "AstaRunSummary"]
