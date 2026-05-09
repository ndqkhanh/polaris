"""RetractionPrecondition tests (v2.2 P29)."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_mcp.retraction import (
    RetractedFetchRefused,
    RetractionPrecondition,
)
from polaris_trust import RetractionWatchDB
from polaris_trust.retractions import RetractionRecord


def _seeded_db(tmp_path: Path, dois: list[str]) -> RetractionWatchDB:
    db = RetractionWatchDB(tmp_path / "retractions.jsonl")
    for d in dois:
        db.add(RetractionRecord(doi=d, reason="test", retraction_date="2025-01-01"))
    return db


def test_check_admits_non_retracted_doi(tmp_path: Path) -> None:
    db = _seeded_db(tmp_path, ["10.1/retracted"])
    pre = RetractionPrecondition(db=db)
    out = pre.check("10.2/clean")
    assert out.ok
    assert out.bright_line is None


def test_check_refuses_retracted_doi(tmp_path: Path) -> None:
    db = _seeded_db(tmp_path, ["10.1/retracted"])
    pre = RetractionPrecondition(db=db)
    out = pre.check("10.1/retracted")
    assert not out.ok
    assert out.bright_line == "BL-RETRACTED-FETCH"
    assert "refused fetch" in out.reason


def test_check_admits_with_explicit_bypass(tmp_path: Path) -> None:
    db = _seeded_db(tmp_path, ["10.1/retracted"])
    pre = RetractionPrecondition(db=db, include_retracted=True)
    out = pre.check("10.1/retracted")
    assert out.ok
    # Bright-line code is still surfaced so the audit row records the bypass.
    assert out.bright_line == "BL-RETRACTED-FETCH"
    assert "HITL bypass" in out.reason


def test_check_or_raise_raises_on_retracted(tmp_path: Path) -> None:
    db = _seeded_db(tmp_path, ["10.1/retracted"])
    pre = RetractionPrecondition(db=db)
    with pytest.raises(RetractedFetchRefused) as excinfo:
        pre.check_or_raise("10.1/retracted")
    assert excinfo.value.bright_line == "BL-RETRACTED-FETCH"


def test_filter_partitions_batch(tmp_path: Path) -> None:
    db = _seeded_db(tmp_path, ["10.1/r1", "10.1/r2"])
    pre = RetractionPrecondition(db=db)
    admitted, refused = pre.filter(["10.1/clean", "10.1/r1", "10.2/also-clean", "10.1/r2"])
    assert admitted == ["10.1/clean", "10.2/also-clean"]
    assert {d.doi for d in refused} == {"10.1/r1", "10.1/r2"}


def test_check_handles_doi_with_url_prefix(tmp_path: Path) -> None:
    """RetractionWatchDB normalises the doi prefix; the precondition follows."""
    db = _seeded_db(tmp_path, ["10.1/x"])
    pre = RetractionPrecondition(db=db)
    assert pre.check("https://doi.org/10.1/x").ok is False
    assert pre.check("doi:10.1/x").ok is False
