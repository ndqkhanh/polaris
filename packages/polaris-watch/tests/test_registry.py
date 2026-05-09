"""WatchRegistry persistence tests."""
from __future__ import annotations

from polaris_watch import WatchRegistry


def test_add_and_persist(tmp_path) -> None:
    reg = WatchRegistry(tmp_path)
    reg.add(
        target_kind="arxiv_topic",
        target_args={"category": "cs.LG", "keywords": ["memory tier"]},
        program_id="thesis-2026",
    )
    reg2 = WatchRegistry(tmp_path)
    entries = reg2.all()
    assert len(entries) == 1
    assert entries[0].target_kind == "arxiv_topic"
    assert entries[0].target_args["category"] == "cs.LG"


def test_disable_excludes_from_enabled(tmp_path) -> None:
    reg = WatchRegistry(tmp_path)
    reg.add(target_kind="rss_feed", target_args={"url": "https://example.org/feed"}, program_id="p")
    reg.add(target_kind="rss_feed", target_args={"url": "https://example.org/other"}, program_id="p")
    reg.disable(0)
    enabled = reg.enabled()
    assert len(enabled) == 1
    assert enabled[0].target_args["url"].endswith("other")


def test_mark_polled_tracks_seen_ids(tmp_path) -> None:
    reg = WatchRegistry(tmp_path)
    e = reg.add(target_kind="rss_feed", target_args={"url": "x"}, program_id="p")
    reg.mark_polled(e, new_seen=["rss:1", "rss:2"])
    reg.mark_polled(e, new_seen=["rss:2", "rss:3"])
    assert set(e.seen_ids or ()) == {"rss:1", "rss:2", "rss:3"}
