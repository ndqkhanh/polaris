"""Institution registry tests (P27)."""
from __future__ import annotations

from polaris_graph import Institution, InstitutionStore


def test_round_trip_and_alias_lookup(tmp_path) -> None:
    s = InstitutionStore(path=tmp_path / "inst.jsonl")
    s.add(Institution(ror_id="r1", name="Example University", aliases=("EU",), country="US"))
    s2 = InstitutionStore(path=tmp_path / "inst.jsonl")
    assert s2.get_by_ror("r1") is not None
    assert s2.get_by_name("EU") is not None
    assert s2.get_by_name("example university") is not None
