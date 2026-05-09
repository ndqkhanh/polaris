"""Phase 1b: Research Wiki tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_core.memory import ResearchWiki
from polaris_core.memory.wiki.store import slugify


def test_slugify_basic() -> None:
    assert slugify("Hello World") == "hello-world"
    assert slugify("  Trim Spaces  ") == "trim-spaces"
    assert slugify("Mix 123 of 456") == "mix-123-of-456"


def test_slugify_empty_raises() -> None:
    with pytest.raises(ValueError):
        slugify("")
    with pytest.raises(ValueError):
        slugify("   ")
    with pytest.raises(ValueError):
        slugify("---")


def test_wiki_write_and_read_round_trip(tmp_path: Path) -> None:
    w = ResearchWiki(tmp_path)
    page = w.write(
        title="Calibrating ResNet-50",
        body="The thing to remember is that softmax is overconfident.\n",
        tags=["calibration", "resnet"],
        sources=["program_graph:paper-arxiv-1234.5678"],
    )
    assert page.slug == "calibrating-resnet-50"
    assert w.has("calibrating-resnet-50")

    loaded = w.read("calibrating-resnet-50")
    assert loaded.title == page.title
    assert loaded.tags == page.tags
    assert loaded.sources == page.sources
    assert "softmax is overconfident" in loaded.body


def test_wiki_explicit_slug_overrides_title_slug(tmp_path: Path) -> None:
    w = ResearchWiki(tmp_path)
    page = w.write(
        title="A Long Title We Don't Want To Slugify Verbatim",
        body="body",
        slug="short-name",
    )
    assert page.slug == "short-name"
    assert w.has("short-name")


def test_wiki_search_by_tag(tmp_path: Path) -> None:
    w = ResearchWiki(tmp_path)
    w.write(title="A", body="body", tags=["calibration"])
    w.write(title="B", body="body", tags=["calibration", "vision"])
    w.write(title="C", body="body", tags=["nlp"])

    cal = w.search_tag("calibration")
    assert {p.slug for p in cal} == {"a", "b"}


def test_wiki_unknown_slug_raises(tmp_path: Path) -> None:
    w = ResearchWiki(tmp_path)
    with pytest.raises(KeyError):
        w.read("nope")


def test_wiki_writes_to_disk_in_markdown_with_frontmatter(tmp_path: Path) -> None:
    w = ResearchWiki(tmp_path)
    w.write(title="Page", body="hello", tags=["t1"])
    text = (tmp_path / "wiki" / "page.md").read_text(encoding="utf-8")
    assert text.startswith("---\n")
    assert "title:" in text
    assert "tags:" in text
    assert "hello" in text


def test_wiki_slugs_returns_sorted_list(tmp_path: Path) -> None:
    w = ResearchWiki(tmp_path)
    w.write(title="zeta", body="b")
    w.write(title="alpha", body="b")
    w.write(title="middle", body="b")
    assert w.slugs() == ("alpha", "middle", "zeta")
