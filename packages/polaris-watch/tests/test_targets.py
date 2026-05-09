"""Target-adapter tests via FakeTransport."""
from __future__ import annotations

from polaris_watch import ArxivTopicTarget, RSSFeedTarget

from .conftest import FakeTransport

ARXIV_FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2306.55555v1</id>
    <title>Memory tiers for long-context agents</title>
    <summary>We propose tiered memory.</summary>
    <published>2026-04-01T00:00:00Z</published>
  </entry>
  <entry>
    <id>http://arxiv.org/abs/2306.66666v1</id>
    <title>Unrelated cooking paper</title>
    <summary>Stir-fry recipes.</summary>
    <published>2026-04-02T00:00:00Z</published>
  </entry>
</feed>
"""

RSS_FEED = b"""<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <item>
      <title>Sample post</title>
      <link>https://example.org/posts/1</link>
      <guid>https://example.org/posts/1</guid>
      <description>An example body.</description>
      <pubDate>Wed, 01 Apr 2026 00:00:00 GMT</pubDate>
    </item>
  </channel>
</rss>
"""


def test_arxiv_topic_returns_hits() -> None:
    fake = FakeTransport()
    fake.add("export.arxiv.org/api/query", ARXIV_FEED)
    t = ArxivTopicTarget(transport=fake)
    hits = t.fetch({"category": "cs.LG", "keywords": ["memory"]})
    ids = {h.target_id for h in hits}
    assert ids == {"arxiv:2306.55555v1", "arxiv:2306.66666v1"}
    assert hits[0].target_kind == "arxiv_topic"


def test_arxiv_topic_no_category_returns_empty() -> None:
    t = ArxivTopicTarget(transport=FakeTransport())
    assert t.fetch({}) == []


def test_rss_feed_parses_items() -> None:
    fake = FakeTransport()
    fake.add("example.org/feed", RSS_FEED)
    t = RSSFeedTarget(transport=fake)
    hits = t.fetch({"url": "https://example.org/feed"})
    assert len(hits) == 1
    h = hits[0]
    assert h.title == "Sample post"
    assert h.url == "https://example.org/posts/1"
    assert h.target_id.startswith("rss:")
