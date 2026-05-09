"""BrowseComp-Plus harness (v2.3 P36).

[BrowseComp-Plus (Waterloo, ACL 2026 Main, arXiv 2508.06600)](https://arxiv.org/abs/2508.06600)
runs the BrowseComp questions on a *fixed corpus* with human-verified
supporting docs and mined hard negatives. Citation accuracy is graded
directly. Polaris's federation + trust-tier produce *better* retrieval
than BM25 or off-the-shelf dense — that's a measurable axis with clear
top-line lift.

The harness ships:

* :class:`BCPTask` / :func:`load_bcp_tasks` — JSONL loader.
* :class:`CitationGrader` — citation-accuracy scorer; checks each
  emitted citation against the task's gold supporting-document set.
* :func:`run_browsecomp_plus` — workflow runner.
* :class:`BCPHarness` — high-level runner with persistence.
"""
from __future__ import annotations

from .citation_grader import CitationGrade, CitationGrader
from .harness import BCPHarness, BCPRunSummary
from .runner import BCPTaskScore, run_browsecomp_plus
from .tasks import DEFAULT_BCP_FIXTURE, BCPTask, load_bcp_tasks

__all__ = [
    "BCPHarness",
    "BCPRunSummary",
    "BCPTask",
    "BCPTaskScore",
    "CitationGrade",
    "CitationGrader",
    "DEFAULT_BCP_FIXTURE",
    "load_bcp_tasks",
    "run_browsecomp_plus",
]
