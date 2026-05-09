"""DRB runner — drives a workflow callable across tasks (P31).

The runner is workflow-agnostic: callers supply a callable that takes
a :class:`Task` and returns a :class:`WorkflowOutput` (report text +
claims + citation tiers). The runner scores each task with the RACE
judge and the FACT scorer, persists the result, and aggregates a
``RunSummary``.

``BL-EVAL-LEAK`` is enforced by ``assert_eval_isolation``: callers
must not pass eval-purpose Evidence rows back to the program graph.
The runner's per-task workflow callable is the choke point.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

from .fact_scorer import FactScore, FactScorer
from .race_judge import RACEJudge, RACEScore
from .tasks import Task


_BRIGHT_LINE_LEAK: str = "BL-EVAL-LEAK"


@dataclass
class WorkflowOutput:
    """Per-task workflow output the runner scores."""

    report_text: str
    claims: list[tuple[str, list[str]]] = field(default_factory=list)
    citation_tiers: list[str] = field(default_factory=list)
    purpose: str = "eval"            # must stay "eval" - BL-EVAL-LEAK


@dataclass(frozen=True)
class TaskScore:
    """Combined RACE + FACT outcome for one task."""

    task: Task
    race: RACEScore
    fact: FactScore


WorkflowFn = Callable[[Task], WorkflowOutput]


def assert_eval_isolation(output: WorkflowOutput) -> None:
    """Guard: refuse to ingest eval outputs back into the program graph.

    The runner calls this before persisting the score row. Any caller
    that wraps a workflow in retrieval / ingest plumbing must check
    ``output.purpose == "eval"`` before any write to ProgramGraph or
    the federation cache.
    """
    if output.purpose != "eval":
        raise ValueError(
            f"{_BRIGHT_LINE_LEAK}: WorkflowOutput.purpose={output.purpose!r} "
            "is not 'eval'; eval task corpora must not enter the program "
            "graph as research evidence."
        )


def run_deep_research_bench(
    tasks: Iterable[Task],
    workflow: WorkflowFn,
    *,
    race_judge: RACEJudge | None = None,
    fact_scorer: FactScorer | None = None,
) -> list[TaskScore]:
    """Run ``workflow`` against each task; return per-task scores.

    Stateless. The CLI / harness layer persists ``TaskScore``s to disk.
    """
    judge = race_judge or RACEJudge()
    scorer = fact_scorer or FactScorer()
    out: list[TaskScore] = []
    for task in tasks:
        output = workflow(task)
        assert_eval_isolation(output)
        race = judge.evaluate(
            task,
            output.report_text,
            citation_count=len(output.citation_tiers),
        )
        fact = scorer.evaluate(
            task_id=task.task_id,
            claims=output.claims,
            citation_tiers=output.citation_tiers,
        )
        out.append(TaskScore(task=task, race=race, fact=fact))
    return out


__all__ = [
    "TaskScore",
    "WorkflowFn",
    "WorkflowOutput",
    "assert_eval_isolation",
    "run_deep_research_bench",
]
