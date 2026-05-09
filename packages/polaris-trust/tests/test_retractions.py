"""RetractionWatchDB tests."""
from __future__ import annotations

from polaris_trust.retractions import RetractionRecord, RetractionWatchDB


def test_round_trip(tmp_path) -> None:
    db = RetractionWatchDB(tmp_path / "rw.jsonl")
    db.add(RetractionRecord(doi="10.1/x", reason="error", retraction_date="2025-01-01"))
    assert db.is_retracted("10.1/x")
    assert db.is_retracted("https://doi.org/10.1/x")
    assert db.is_retracted("DOI:10.1/X")
    assert not db.is_retracted("10.1/y")
    rec = db.get("10.1/x")
    assert rec is not None
    assert rec.reason == "error"


def test_persists_across_instances(tmp_path) -> None:
    p = tmp_path / "rw.jsonl"
    db = RetractionWatchDB(p)
    db.add(RetractionRecord(doi="10.2/y"))
    db2 = RetractionWatchDB(p)
    assert db2.is_retracted("10.2/y")
    assert len(db2) == 1


def test_ingest_csv(tmp_path) -> None:
    csv_path = tmp_path / "rw.csv"
    csv_path.write_text(
        "OriginalPaperDOI,RetractionNature,RetractionDate\n"
        "10.3/a,error,2024-06-01\n"
        "10.3/b,fraud,2025-01-01\n",
        encoding="utf-8",
    )
    db = RetractionWatchDB(tmp_path / "rw.jsonl")
    n = db.ingest_csv(csv_path)
    assert n == 2
    assert db.is_retracted("10.3/a")
    assert db.is_retracted("10.3/b")
