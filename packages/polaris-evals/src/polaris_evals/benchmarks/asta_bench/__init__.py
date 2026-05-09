"""AstaBench harness (v2.3 P36).

[Ai2 AstaBench](https://allenai.org/asta/bench) — 2,400+ problems
across 11 sub-benchmarks in four categories (literature understanding,
code/execution, data analysis, end-to-end discovery), with 16
leaderboards including a *cost-efficiency* axis.

Polaris's distinctive surface (federation + trust tiers + cross-family
review) maps onto the **literature-understanding** category most
directly; the cost axis fits Polaris's deterministic harness without
modification. The harness ships:

* :class:`AstaTask` / :func:`load_asta_tasks` — JSONL loader.
* :class:`AstaSubBench` — closed enum of the 11 sub-benchmarks.
* :class:`CostMeter` — wall-time + USD tracking; emits the cost-axis
  metric AstaBench requires for leaderboard submissions.
* :func:`run_asta_bench` — runs a workflow callable across tasks of a
  selected sub-bench; returns per-task scores.
* :class:`AstaHarness` — high-level runner with persistence.
"""
from __future__ import annotations

from .cost_metric import CostMeter, CostReport
from .harness import AstaHarness, AstaRunSummary
from .runner import AstaTaskScore, run_asta_bench
from .tasks import (
    DEFAULT_ASTA_FIXTURE,
    AstaSubBench,
    AstaTask,
    load_asta_tasks,
)

__all__ = [
    "AstaHarness",
    "AstaRunSummary",
    "AstaSubBench",
    "AstaTask",
    "AstaTaskScore",
    "CostMeter",
    "CostReport",
    "DEFAULT_ASTA_FIXTURE",
    "load_asta_tasks",
    "run_asta_bench",
]
