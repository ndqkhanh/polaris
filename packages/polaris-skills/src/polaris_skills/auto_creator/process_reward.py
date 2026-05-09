"""AgentPRM / HiPRAG process-reward rubrics (v2.4 P40).

Process Reward Models (PRMs) reward *intermediate* quality, not just
final outcomes. Even without retraining, the rubrics themselves are
usable as ``BL-PROMOTE-SKILL`` eval-gate criteria — the auto_creator
can reject a candidate skill that fails to lift a hierarchical-PRM
score on a held-out trace set.

Two rubrics ship:

* :class:`PromiseAndProgressRubric` (AgentPRM) — scores whether each
  step's stated *promise* (what the step claims it will achieve) is
  matched by the step's *progress* (what it actually advances).
* :class:`HierarchicalRetrievalRubric` (HiPRAG) — scores three layers
  separately: query-decomposition, retrieval, synthesis.

Both expose ``score(trace)`` returning a deterministic float in
``[0, 1]``. Sources:
[AgentPRM (arXiv 2511.08325)](https://arxiv.org/abs/2511.08325),
[HiPRAG (arXiv 2510.07794)](https://arxiv.org/abs/2510.07794),
[GRPO is Secretly a PRM (arXiv 2509.21154)](https://arxiv.org/abs/2509.21154).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable


_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z\-']{3,}")


@dataclass(frozen=True)
class StepRecord:
    """One step in a trace.

    ``promise`` is the stated intent ("I will retrieve papers on X").
    ``progress`` is the realised content (the actual retrieved
    snippets / produced text). The rubric measures alignment.
    """

    promise: str
    progress: str
    layer: str = ""           # "query" / "retrieval" / "synthesis" for HiPRAG


@dataclass(frozen=True)
class StepScore:
    """Per-step rubric outcome."""

    step_index: int
    score: float
    reason: str = ""


@dataclass
class PromiseAndProgressRubric:
    """AgentPRM — Jaccard alignment between promise and progress per step.

    The aggregate trace score is the mean of per-step alignments.
    """

    min_alignment_for_credit: float = 0.2

    def score(self, trace: Iterable[StepRecord]) -> float:
        per_step = list(self.score_steps(trace))
        if not per_step:
            return 0.0
        return sum(s.score for s in per_step) / len(per_step)

    def score_steps(self, trace: Iterable[StepRecord]) -> list[StepScore]:
        out: list[StepScore] = []
        for i, step in enumerate(trace):
            promise = _content_tokens(step.promise)
            progress = _content_tokens(step.progress)
            if not promise:
                out.append(StepScore(step_index=i, score=0.0, reason="empty promise"))
                continue
            overlap = len(promise & progress) / len(promise | progress) if progress else 0.0
            credited = overlap if overlap >= self.min_alignment_for_credit else 0.0
            out.append(StepScore(
                step_index=i, score=credited,
                reason=f"jaccard={overlap:.2f}",
            ))
        return out


@dataclass
class HierarchicalRetrievalRubric:
    """HiPRAG — separate scores for query-decomposition / retrieval / synthesis.

    Each layer scores the same way as :class:`PromiseAndProgressRubric`
    but only over steps tagged with that layer. The overall score is
    a weighted sum (default weights: 0.3 / 0.4 / 0.3).
    """

    weight_query: float = 0.3
    weight_retrieval: float = 0.4
    weight_synthesis: float = 0.3
    inner: PromiseAndProgressRubric = None      # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.inner is None:
            object.__setattr__(self, "inner", PromiseAndProgressRubric())

    def score(self, trace: Iterable[StepRecord]) -> float:
        steps = list(trace)
        q = [s for s in steps if s.layer == "query"]
        r = [s for s in steps if s.layer == "retrieval"]
        sy = [s for s in steps if s.layer == "synthesis"]
        sq = self.inner.score(q) if q else 0.0
        sr = self.inner.score(r) if r else 0.0
        ss = self.inner.score(sy) if sy else 0.0
        return (
            self.weight_query * sq
            + self.weight_retrieval * sr
            + self.weight_synthesis * ss
        )

    def per_layer(self, trace: Iterable[StepRecord]) -> dict[str, float]:
        steps = list(trace)
        return {
            "query": self.inner.score([s for s in steps if s.layer == "query"]),
            "retrieval": self.inner.score([s for s in steps if s.layer == "retrieval"]),
            "synthesis": self.inner.score([s for s in steps if s.layer == "synthesis"]),
        }


def _content_tokens(text: str) -> set[str]:
    return {tok.lower() for tok in _TOKEN_RE.findall(text or "")}


__all__ = [
    "HierarchicalRetrievalRubric",
    "PromiseAndProgressRubric",
    "StepRecord",
    "StepScore",
]
