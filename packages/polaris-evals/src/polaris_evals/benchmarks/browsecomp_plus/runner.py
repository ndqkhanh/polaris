"""BrowseComp-Plus runner (P36)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable

from ..deep_research_bench.runner import (
    WorkflowOutput,
    assert_eval_isolation,
)
from .citation_grader import CitationGrade, CitationGrader
from .tasks import BCPTask


@dataclass(frozen=True)
class BCPTaskScore:
    task: BCPTask
    grade: CitationGrade
    emitted_doc_ids: tuple[str, ...]
    emitted_answer: str


@dataclass
class BCPWorkflowOutput:
    """Per-task BCP workflow output."""

    answer: str
    emitted_doc_ids: tuple[str, ...]
    purpose: str = "eval"


WorkflowFn = Callable[[BCPTask], BCPWorkflowOutput]


def run_browsecomp_plus(
    tasks: Iterable[BCPTask],
    workflow: WorkflowFn,
    *,
    grader: CitationGrader | None = None,
) -> list[BCPTaskScore]:
    grader = grader or CitationGrader()
    out: list[BCPTaskScore] = []
    for task in tasks:
        output = workflow(task)
        # BCP outputs use a separate dataclass; reuse BL-EVAL-LEAK
        # discipline via an isomorphic adapter.
        assert_eval_isolation(WorkflowOutput(
            report_text=output.answer, claims=[],
            citation_tiers=[], purpose=output.purpose,
        ))
        grade = grader.grade(
            emitted_doc_ids=output.emitted_doc_ids,
            gold_doc_ids=task.gold_doc_ids,
            emitted_answer=output.answer,
            expected_answer=task.expected_answer,
        )
        out.append(BCPTaskScore(
            task=task, grade=grade,
            emitted_doc_ids=output.emitted_doc_ids,
            emitted_answer=output.answer,
        ))
    return out


__all__ = ["BCPTaskScore", "BCPWorkflowOutput", "WorkflowFn", "run_browsecomp_plus"]
