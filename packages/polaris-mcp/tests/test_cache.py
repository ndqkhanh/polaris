"""Tests for the hash-addressed cache."""
from __future__ import annotations

import json

import pytest

from polaris_mcp.cache import HashAddressedCache, TamperEvidenceError


def test_put_and_get_round_trip(tmp_path) -> None:
    cache = HashAddressedCache(tmp_path)
    body = b"hello world"
    entry = cache.put(
        body=body,
        source_kind="arxiv",
        source_id="2306.01234",
        source_version="v1",
        content_type="application/atom+xml",
    )
    assert entry.body_path.read_bytes() == body
    fetched = cache.get(
        source_kind="arxiv", source_id="2306.01234", source_version="v1"
    )
    assert fetched is not None
    assert fetched.sha256 == entry.sha256
    meta = json.loads(fetched.meta_path.read_text())
    assert meta["source_kind"] == "arxiv"
    assert meta["content_type"] == "application/atom+xml"


def test_miss_returns_none(tmp_path) -> None:
    cache = HashAddressedCache(tmp_path)
    assert cache.get(source_kind="arxiv", source_id="missing", source_version="v1") is None


def test_tamper_evidence_on_hash_mismatch(tmp_path) -> None:
    cache = HashAddressedCache(tmp_path)
    cache.put(body=b"v1 body", source_kind="arxiv", source_id="x", source_version="v1")
    with pytest.raises(TamperEvidenceError):
        # Same (kind, id, version) but a different body → different hash.
        cache.put(body=b"v1 body - tampered", source_kind="arxiv", source_id="x", source_version="v1")


def test_idempotent_put_same_body(tmp_path) -> None:
    cache = HashAddressedCache(tmp_path)
    e1 = cache.put(body=b"abc", source_kind="arxiv", source_id="x", source_version="v1")
    e2 = cache.put(body=b"abc", source_kind="arxiv", source_id="x", source_version="v1")
    assert e1.sha256 == e2.sha256
    # Re-put should not append a duplicate index row.
    lines = (cache.root / "index.jsonl").read_text().splitlines()
    assert len(lines) == 1


def test_index_persists_across_instances(tmp_path) -> None:
    c1 = HashAddressedCache(tmp_path)
    c1.put(body=b"persist me", source_kind="arxiv", source_id="x", source_version="v1")
    c2 = HashAddressedCache(tmp_path)
    assert c2.get(source_kind="arxiv", source_id="x", source_version="v1") is not None


def test_stats_track_hits_and_misses(tmp_path) -> None:
    cache = HashAddressedCache(tmp_path)
    cache.put(body=b"hi", source_kind="arxiv", source_id="x", source_version="v1")
    cache.get(source_kind="arxiv", source_id="x", source_version="v1")    # hit
    cache.get(source_kind="arxiv", source_id="missing", source_version="v1")   # miss
    s = cache.stats()
    assert s["hits"] == 1
    assert s["misses"] == 1
    assert s["entries"] == 1
