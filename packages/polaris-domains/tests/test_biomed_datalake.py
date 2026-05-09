"""Biomed datalake + Know-How Library tests (v2.4 P41)."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_domains.biomed.datalake import (
    DatalakeEntry,
    DatalakeKind,
    DatalakePHIError,
    DatalakeRegistry,
)
from polaris_domains.biomed.know_how import KnowHowLibrary, ProtocolEntry


# --- DatalakeRegistry ------------------------------------------------------


def test_register_admits_clean_entry(tmp_path: Path) -> None:
    reg = DatalakeRegistry(tmp_path)
    entry = DatalakeEntry(
        entry_id="rna-seq-1",
        kind=DatalakeKind.EXPRESSION,
        path=tmp_path / "rna",
    )
    out = reg.register(entry)
    assert out.refreshed_ts > 0
    assert reg.has("rna-seq-1")


def test_register_blocks_phi_without_deidentification(tmp_path: Path) -> None:
    reg = DatalakeRegistry(tmp_path)
    entry = DatalakeEntry(
        entry_id="cohort-1",
        kind=DatalakeKind.CLINICAL,
        path=tmp_path / "cohort",
        contains_phi=True,
        deidentified=False,
    )
    with pytest.raises(DatalakePHIError) as excinfo:
        reg.register(entry)
    assert "BL-DATALAKE-PHI" in str(excinfo.value)


def test_register_admits_deidentified_phi_under_review(tmp_path: Path) -> None:
    """Deidentified PHI passes the gate (verdict=review, not block)."""
    reg = DatalakeRegistry(tmp_path)
    entry = DatalakeEntry(
        entry_id="cohort-2",
        kind=DatalakeKind.CLINICAL,
        path=tmp_path / "cohort",
        contains_phi=True,
        deidentified=True,
    )
    out = reg.register(entry)
    assert reg.has("cohort-2")


def test_round_trip_persists_across_reload(tmp_path: Path) -> None:
    reg = DatalakeRegistry(tmp_path)
    reg.register(DatalakeEntry(entry_id="a", kind=DatalakeKind.PROTOCOL, path=tmp_path / "a"))
    reg.register(DatalakeEntry(entry_id="b", kind=DatalakeKind.LITERATURE, path=tmp_path / "b"))
    fresh = DatalakeRegistry(tmp_path)
    assert len(fresh) == 2
    assert fresh.has("a") and fresh.has("b")


def test_filter_by_kind(tmp_path: Path) -> None:
    reg = DatalakeRegistry(tmp_path)
    reg.register(DatalakeEntry(entry_id="p1", kind=DatalakeKind.PROTOCOL, path=tmp_path / "p1"))
    reg.register(DatalakeEntry(entry_id="lit", kind=DatalakeKind.LITERATURE, path=tmp_path / "lit"))
    protos = reg.all(kind=DatalakeKind.PROTOCOL)
    assert len(protos) == 1
    assert protos[0].entry_id == "p1"


def test_refresh_re_runs_phi_gate(tmp_path: Path) -> None:
    reg = DatalakeRegistry(tmp_path)
    reg.register(DatalakeEntry(
        entry_id="cohort-3", kind=DatalakeKind.CLINICAL,
        path=tmp_path / "cohort", contains_phi=True, deidentified=True,
    ))
    refreshed = reg.refresh("cohort-3")
    assert refreshed.refreshed_ts > 0


# --- KnowHowLibrary --------------------------------------------------------


def test_register_protocol_round_trip(tmp_path: Path) -> None:
    lib = KnowHowLibrary(tmp_path)
    lib.register(ProtocolEntry(
        protocol_id="cv-cycling",
        title="Cyclic Voltammetry on Lithium Electrodes",
        version="v1.0", trust_tier="T1-PEER-REVIEWED",
        body_md="# Steps\n1. ...\n",
        reviewer="alice",
    ))
    fresh = KnowHowLibrary(tmp_path)
    assert fresh.has("cv-cycling")
    assert fresh.get("cv-cycling").trust_tier == "T1-PEER-REVIEWED"


def test_register_protocol_duplicate_raises(tmp_path: Path) -> None:
    lib = KnowHowLibrary(tmp_path)
    lib.register(ProtocolEntry(protocol_id="x", title="x", version="1"))
    with pytest.raises(ValueError):
        lib.register(ProtocolEntry(protocol_id="x", title="y", version="2"))


def test_protocols_filterable_by_tier(tmp_path: Path) -> None:
    lib = KnowHowLibrary(tmp_path)
    lib.register(ProtocolEntry(protocol_id="t1", title="t1", version="1",
                                trust_tier="T1-PEER-REVIEWED"))
    lib.register(ProtocolEntry(protocol_id="t2", title="t2", version="1",
                                trust_tier="T2-PREPRINT"))
    t1_only = lib.by_tier("T1-PEER-REVIEWED")
    assert {p.protocol_id for p in t1_only} == {"t1"}
