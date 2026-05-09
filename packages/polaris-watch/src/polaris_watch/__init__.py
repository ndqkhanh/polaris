"""Polaris continual ingestion (P23) — daemon idle policy that pulls
novel evidence from per-program watch-lists at constant cycle cost.

v0.2.0 ships:

- :class:`WatchRegistry` — JSONL-backed per-program watch-list.
- :class:`ArxivTopicTarget`, :class:`RSSFeedTarget` — two target
  adapters using :mod:`polaris_mcp.servers.http`.
- :class:`Poller` — cost-bounded poll engine.
- :class:`NoveltyScorer` — fast-slot dedupe + relevance filter.
- :func:`enqueue_triage_tasks` — adapter that drops survivors into
  the daemon backlog (callable; daemon wires it in P23 idle policy).

See [`docs/research/p23-continual-ingestion.md`](../../../../docs/research/p23-continual-ingestion.md).
"""
from __future__ import annotations

from .enqueue import enqueue_triage_tasks
from .novelty import NoveltyScorer
from .poller import PollResult, Poller
from .registry import WatchEntry, WatchRegistry
from .targets import ArxivTopicTarget, RSSFeedTarget, WatchHit, WatchTarget

__version__ = "0.2.0"
__all__ = [
    "ArxivTopicTarget",
    "NoveltyScorer",
    "PollResult",
    "Poller",
    "RSSFeedTarget",
    "WatchEntry",
    "WatchHit",
    "WatchRegistry",
    "WatchTarget",
    "__version__",
    "enqueue_triage_tasks",
]
