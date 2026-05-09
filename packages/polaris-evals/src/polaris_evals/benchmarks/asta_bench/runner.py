"""AstaBench runner (P36)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable

from ..deep_research_bench.runner import (
    WorkflowOutput,
    assert_eval_isolation,
)
from .cost_metric import CostMeter
from .tasks import AstaTask


@dataclass(frozen=True)
class AstaTaskScore:
    """Per-task AstaBench outcome."""

    task: AstaTask
    score: float                    # keyword-coverage proxy in [0, 1]
    citation_count: int
    usd_cost: float


WorkflowFn = Callable[[AstaTask], WorkflowOutput]


def run_asta_bench(
    tasks: Iterable[AstaTask],
    workflow: WorkflowFn,
    *,
    cost_meter: CostMeter | None = None,
    cost_per_task_usd: float = 0.0,
) -> list[AstaTaskScore]:
    """Run ``workflow`` across tasks; track AstaBench's cost axis."""
    meter = cost_meter or CostMeter()
    if not meter.started_ts:
        meter.start()
    out: list[AstaTaskScore] = []
    for task in tasks:
        output = workflow(task)
        assert_eval_isolation(output)
        score = _coverage_score(task.expected_keywords, output.report_text)
        meter.add_task(usd=cost_per_task_usd)
        out.append(AstaTaskScore(
            task=task,
            score=score,
            citation_count=len(output.citation_tiers),
            usd_cost=cost_per_task_usd,
        ))
    meter.stop()
    return out


def _coverage_score(expected: tuple[str, ...], report_text: str) -> float:
    if not expected:
        return 0.0
    body = (report_text or "").lower()
    hit = sum(1 for kw in expected if kw.lower() in body)
    return hit / float(len(expected))


__all__ = ["AstaTaskScore", "WorkflowFn", "run_asta_bench"]
