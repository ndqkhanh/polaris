"""Fingerprint tests."""
from __future__ import annotations

from polaris_graph import AuthorFingerprint, build_author_fingerprint
from polaris_mcp.schema import Work


def _w(title: str, *, year: int = 2024, venue: str = "ICLR", abstract: str = "") -> Work:
    return Work(canonical_id=f"openalex:{hash(title)}", title=title, year=year, venue=venue, abstract=abstract)


def test_fingerprint_extracts_topic_terms_from_titles() -> None:
    works = [
        _w("Reasoning bank for long-context agents"),
        _w("Memory tiers and reasoning-bank lessons"),
        _w("Tiered memory survey"),
    ]
    fp = build_author_fingerprint("A. Adams", works, top_k=5)
    assert fp.output_volume == 3
    assert "reasoning" in fp.topic_terms or "memory" in fp.topic_terms
    assert fp.earliest_year == 2024
    assert fp.latest_year == 2024
    assert fp.venue_counts[0][0] == "ICLR"


def test_fingerprint_overlap_score_zero_without_topics() -> None:
    fp = AuthorFingerprint(name="Empty")
    assert fp.overlap_score(["a", "b"]) == 0.0


def test_fingerprint_overlap_score_jaccard_like() -> None:
    fp = AuthorFingerprint(name="Author", topic_terms=("memory", "tier", "agent"))
    score = fp.overlap_score(["memory", "tier", "novel"])
    assert 0.0 < score < 1.0


def test_fingerprint_handles_empty_works() -> None:
    fp = build_author_fingerprint("Z", [])
    assert fp.output_volume == 0
    assert fp.topic_terms == ()
