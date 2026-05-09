"""BrowseComp-Plus citation grader — precision + recall vs. gold doc set."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CitationGrade:
    """Per-task citation grading outcome."""

    precision: float           # |emitted ∩ gold| / |emitted|
    recall: float              # |emitted ∩ gold| / |gold|
    f1: float
    answer_match: bool
    overall: float             # 0.5 * f1 + 0.5 * answer_match


@dataclass
class CitationGrader:
    """Grade emitted citations against the task's gold supporting set."""

    def grade(
        self,
        *,
        emitted_doc_ids: tuple[str, ...],
        gold_doc_ids: tuple[str, ...],
        emitted_answer: str,
        expected_answer: str,
    ) -> CitationGrade:
        emitted = set(emitted_doc_ids)
        gold = set(gold_doc_ids)
        intersect = emitted & gold

        precision = (len(intersect) / len(emitted)) if emitted else 0.0
        recall = (len(intersect) / len(gold)) if gold else 0.0
        if precision + recall > 0:
            f1 = 2 * precision * recall / (precision + recall)
        else:
            f1 = 0.0

        answer_match = _normalise(emitted_answer) == _normalise(expected_answer)
        overall = 0.5 * f1 + 0.5 * (1.0 if answer_match else 0.0)
        return CitationGrade(
            precision=precision, recall=recall, f1=f1,
            answer_match=answer_match, overall=overall,
        )


def _normalise(text: str) -> str:
    return " ".join((text or "").strip().lower().split())


__all__ = ["CitationGrade", "CitationGrader"]
