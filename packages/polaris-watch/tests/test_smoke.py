"""Smoke tests for polaris-watch v0.2.0."""
from __future__ import annotations

from polaris_watch import (
    ArxivTopicTarget,
    NoveltyScorer,
    Poller,
    RSSFeedTarget,
    WatchEntry,
    WatchRegistry,
    enqueue_triage_tasks,
)


def test_polaris_watch_imports() -> None:
    import polaris_watch

    assert polaris_watch.__version__ == "0.2.0"


def test_surface_present() -> None:
    assert WatchRegistry is not None
    assert WatchEntry is not None
    assert ArxivTopicTarget is not None
    assert RSSFeedTarget is not None
    assert NoveltyScorer is not None
    assert Poller is not None
    assert enqueue_triage_tasks is not None
