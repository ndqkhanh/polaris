"""Public-leaderboard benchmark harnesses.

Each submodule wraps an external research-agent benchmark behind a
common runner contract so ``polaris-evals`` can score Polaris on the
same axis the public leaderboard tracks.

* ``deep_research_bench`` — Tsinghua RACE + FACT 100-task bench
  (P31).
* ``asta_bench`` — Ai2 multi-axis bench with cost-efficiency
  (P36).
* ``browsecomp_plus`` — Waterloo fixed-corpus + graded citations
  (P36).
"""
from __future__ import annotations

from . import asta_bench, browsecomp_plus, deep_research_bench

__all__ = ["asta_bench", "browsecomp_plus", "deep_research_bench"]
