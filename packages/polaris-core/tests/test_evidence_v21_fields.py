"""Phase 21: Evidence schema extension — federated source labels.

Adds tests for the four new optional fields on :class:`Evidence`:
``source_kind``, ``source_id``, ``source_version``, ``trust_tier``.
Defaults preserve legacy rows: pre-P21 rows read back with
``trust_tier="legacy"`` and empty source labels.
"""
from __future__ import annotations

from polaris_core.memory import Evidence


def test_legacy_row_reads_with_legacy_trust_tier() -> None:
    legacy_row = {
        "kind": "paper",
        "locator": "program_graph:p-1",
        "hash": "abc",
        "captured_ts": 0.0,
        "note": "",
    }
    e = Evidence.from_json(legacy_row)
    assert e.trust_tier == "legacy"
    assert e.source_kind == ""
    assert e.source_id == ""
    assert e.source_version == ""


def test_v21_row_round_trip() -> None:
    e = Evidence(
        kind="paper",
        locator="https://arxiv.org/abs/2306.01234v2",
        hash="deadbeef",
        captured_ts=1.0,
        source_kind="arxiv",
        source_id="2306.01234",
        source_version="v2",
        trust_tier="T2-PREPRINT",
    )
    doc = e.to_json()
    assert doc["source_kind"] == "arxiv"
    assert doc["source_id"] == "2306.01234"
    assert doc["source_version"] == "v2"
    assert doc["trust_tier"] == "T2-PREPRINT"
    e2 = Evidence.from_json(doc)
    assert e2 == e


def test_default_construction_marks_legacy() -> None:
    # Constructed without v2.1 kwargs → backwards-compatible defaults.
    e = Evidence(kind="paper", locator="x")
    assert e.trust_tier == "legacy"
    assert e.source_kind == ""
