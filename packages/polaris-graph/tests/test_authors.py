"""Author memory tests (P27)."""
from __future__ import annotations

from polaris_graph import AuthorDeduper, AuthorRecord, AuthorStore, dedupe_author_names


def test_store_round_trip(tmp_path) -> None:
    store = AuthorStore(path=tmp_path / "authors.jsonl")
    store.add(AuthorRecord(name="Alice Adams", orcid="0000-0001-2345-6789", consent_to_track=True))
    store2 = AuthorStore(path=tmp_path / "authors.jsonl")
    rec = store2.get_by_orcid("0000-0001-2345-6789")
    assert rec is not None
    assert rec.name == "Alice Adams"


def test_dedupe_collapses_initials() -> None:
    groups = dedupe_author_names(["A. Adams", "Alice Adams", "Adams, Alice"])
    assert len(groups) == 1
    only = next(iter(groups.values()))
    assert "Alice Adams" in only


def test_deduper_finds_aliased_record(tmp_path) -> None:
    store = AuthorStore(path=tmp_path / "authors.jsonl")
    store.add(AuthorRecord(name="Alice Adams", aliases=("A. Adams",)))
    deduper = AuthorDeduper(store)
    rec = deduper.resolve("A. Adams")
    assert rec is not None
    assert rec.name == "Alice Adams"


def test_deduper_returns_none_when_unknown(tmp_path) -> None:
    store = AuthorStore(path=tmp_path / "authors.jsonl")
    deduper = AuthorDeduper(store)
    assert deduper.resolve("Unknown Person") is None
