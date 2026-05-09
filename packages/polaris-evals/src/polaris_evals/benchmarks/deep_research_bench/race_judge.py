"""RACE rubric judge (P31).

The RACE rubric scores a research report on four sub-axes:

* **Insightfulness** - non-obvious connections / novelty.
* **Depth** - per-claim grounding richness.
* **Structure** - whether the report follows a coherent outline.
* **Breadth** - coverage of the relevant literature.

DRB applies *dynamic weights* per field category - CS/ML weights
insight higher, biomed weights depth higher. The judge is structured
so an LLM-backed override only has to replace ``_score_criterion``;
the weight policy and aggregation stay deterministic.

The default ``_score_criterion`` is dependency-free: it counts
ground-truth-keyword coverage in the report text, normalised against
expected citation count. Real production runs swap this for a
cross-family LLM judge.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .tasks import Task, TaskFieldCategory


# Per-category weight vector. Keys: insightfulness, depth, structure, breadth.
# Each row sums to 1.0; CS/ML and Math are insight-heavy, biomed and
# engineering are depth-heavy, social/humanities prize structure +
# breadth.
_WEIGHTS: dict[TaskFieldCategory, tuple[float, float, float, float]] = {
    TaskFieldCategory.CS_ML:        (0.35, 0.25, 0.20, 0.20),
    TaskFieldCategory.MATH:         (0.30, 0.30, 0.25, 0.15),
    TaskFieldCategory.BIOMED:       (0.20, 0.40, 0.20, 0.20),
    TaskFieldCategory.PHYSICS:      (0.25, 0.30, 0.25, 0.20),
    TaskFieldCategory.ENGINEERING:  (0.20, 0.35, 0.25, 0.20),
    TaskFieldCategory.SOCIAL:       (0.20, 0.25, 0.30, 0.25),
    TaskFieldCategory.HUMANITIES:   (0.20, 0.20, 0.30, 0.30),
    TaskFieldCategory.OTHER:        (0.25, 0.25, 0.25, 0.25),
}

_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z\-']{2,}")


@dataclass(frozen=True)
class RACEScore:
    """Per-task RACE outcome."""

    task_id: str
    insightfulness: float
    depth: float
    structure: float
    breadth: float
    weights: tuple[float, float, float, float]
    overall: float
    reason: str = ""


@dataclass
class RACEJudge:
    """Dynamic-weight RACE rubric judge."""

    def evaluate(self, task: Task, report_text: str, *, citation_count: int) -> RACEScore:
        report_tokens = _content_tokens(report_text)
        keywords = {k.lower() for k in task.ground_truth_keywords}
        insight = self._score_insightfulness(report_tokens, keywords)
        depth = self._score_depth(citation_count, task.expected_min_citations)
        structure = self._score_structure(report_text)
        breadth = self._score_breadth(report_tokens, keywords)
        w = _WEIGHTS.get(task.field_category, _WEIGHTS[TaskFieldCategory.OTHER])
        overall = (
            insight * w[0] + depth * w[1] + structure * w[2] + breadth * w[3]
        )
        return RACEScore(
            task_id=task.task_id,
            insightfulness=insight,
            depth=depth,
            structure=structure,
            breadth=breadth,
            weights=w,
            overall=overall,
            reason=f"race-judge: weights={w}, overall={overall:.3f}",
        )

    # --- subclass hooks ------------------------------------------------

    def _score_insightfulness(self, report_tokens: set[str], keywords: set[str]) -> float:
        if not keywords:
            return 0.0
        return min(1.0, len(report_tokens & keywords) / max(1, len(keywords)))

    def _score_depth(self, citation_count: int, expected: int) -> float:
        if expected <= 0:
            return 1.0 if citation_count > 0 else 0.0
        return min(1.0, citation_count / float(expected))

    def _score_structure(self, report_text: str) -> float:
        # Crude proxy: presence of section headers (`#` or numbered
        # list items at the start of a line). Low ceiling but correctly
        # rewards structured drafts and penalises wall-of-text reports.
        if not report_text.strip():
            return 0.0
        lines = report_text.splitlines()
        header_lines = sum(
            1 for ln in lines
            if ln.strip().startswith(("#", "1.", "2.", "3.", "4.", "5."))
        )
        return min(1.0, header_lines / 4.0)

    def _score_breadth(self, report_tokens: set[str], keywords: set[str]) -> float:
        # Same shape as insight but tilted: how *many* of the keywords
        # appear (count, not just any). Rewards reports that cover the
        # full keyword set vs. ones that nail one keyword densely.
        if not keywords:
            return 0.0
        return len(report_tokens & keywords) / float(len(keywords))


def _content_tokens(text: str) -> set[str]:
    return {tok.lower() for tok in _TOKEN_RE.findall(text or "")}


__all__ = ["RACEJudge", "RACEScore"]
