"""Schema tests — Work canonical id derivation and SOURCE_KINDS taxonomy."""
from __future__ import annotations

import pytest

from polaris_mcp import SOURCE_KINDS, Work


def test_canonical_id_prefers_doi() -> None:
    cid = Work.derive_canonical_id(doi="10.1/x", arxiv_id="2306.1", openalex_id="W1")
    assert cid == "doi:10.1/x"


def test_canonical_id_falls_through_to_arxiv() -> None:
    cid = Work.derive_canonical_id(arxiv_id="2306.1", openalex_id="W1")
    assert cid == "arxiv:2306.1"


def test_canonical_id_falls_through_to_openalex() -> None:
    cid = Work.derive_canonical_id(openalex_id="https://openalex.org/W123")
    assert cid.startswith("openalex:")


def test_canonical_id_uses_fallback() -> None:
    cid = Work.derive_canonical_id(fallback="custom:abc")
    assert cid == "custom:abc"


def test_canonical_id_raises_without_anything() -> None:
    with pytest.raises(ValueError):
        Work.derive_canonical_id()


def test_source_kinds_includes_three_servers() -> None:
    assert "arxiv" in SOURCE_KINDS
    assert "openalex" in SOURCE_KINDS
    assert "crossref" in SOURCE_KINDS


def test_work_to_json_round_trip_shape() -> None:
    w = Work(canonical_id="doi:1", title="t", doi="1")
    doc = w.to_json()
    assert doc["canonical_id"] == "doi:1"
    assert doc["title"] == "t"
    assert "raw" not in doc   # raw is intentionally excluded from json shape
