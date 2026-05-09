"""Deep Research Bench harness (v2.2 P31).

[DeepResearch Bench (Tsinghua, arXiv 2506.11763)](https://arxiv.org/abs/2506.11763)
ships 100 PhD-level research tasks across 22 fields. Two scoring axes:

* **RACE** — judge-driven, dynamic-weight rubric over four sub-axes
  (insightfulness, depth, structure, breadth). The weights vary by
  task category.
* **FACT** — citation trustworthiness × factual abundance. Polaris's
  ``polaris-evals.faithfulness`` + ``polaris-trust.tier`` scoring is
  the natural implementation.

The harness ships:

* :class:`Task` and :func:`load_tasks` — JSONL-backed task spec loader.
* :class:`RACEJudge` — dynamic-weight rubric judge; deterministic
  default, LLM-backed override via ``_score_criterion``.
* :class:`FactScorer` — FACT axis composing faithfulness + trust-tier
  weighting.
* :func:`run_deep_research_bench` — runs tasks against a caller-
  supplied workflow callable; emits per-task JSONL to
  ``~/.polaris/evals/drb/<run_id>/``.
* :class:`DeepResearchHarness` — high-level runner used by the CLI.
* :func:`assert_eval_isolation` — ``BL-EVAL-LEAK`` guard refusing to
  ingest eval tasks back into the program graph.

The default 5-task fixture (``DEFAULT_FIXTURE_TASKS``) lets the test
suite run end-to-end without external corpora.
"""
from __future__ import annotations

from .fact_scorer import FactScore, FactScorer
from .harness import DeepResearchHarness, RunSummary
from .race_judge import RACEScore, RACEJudge
from .runner import assert_eval_isolation, run_deep_research_bench
from .tasks import (
    DEFAULT_FIXTURE_TASKS,
    Task,
    TaskFieldCategory,
    load_tasks,
)

__all__ = [
    "DEFAULT_FIXTURE_TASKS",
    "DeepResearchHarness",
    "FactScore",
    "FactScorer",
    "RACEJudge",
    "RACEScore",
    "RunSummary",
    "Task",
    "TaskFieldCategory",
    "assert_eval_isolation",
    "load_tasks",
    "run_deep_research_bench",
]
