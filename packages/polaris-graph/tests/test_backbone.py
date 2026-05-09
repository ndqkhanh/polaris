"""Tests for the OpenAlex-backed citation backbone."""
from __future__ import annotations

from polaris_graph import OpenAlexBackbone

from .conftest import FakeTransport


def _work_doc(oid: str, title: str, *, refs: list[str] | None = None, doi: str = "") -> dict:
    return {
        "id": oid,
        "doi": f"https://doi.org/{doi}" if doi else "",
        "title": title,
        "publication_year": 2025,
        "host_venue": {"display_name": "ICLR"},
        "authorships": [{"author": {"display_name": "Some Author"}}],
        "referenced_works": refs or [],
        "cited_by_count": 7,
    }


def test_get_work_by_doi() -> None:
    fake = FakeTransport()
    fake.add_json("/works/doi:", _work_doc("https://openalex.org/W1", "Seed paper", doi="10.1/x"))
    bb = OpenAlexBackbone(transport=fake)
    work = bb.get_work("doi:10.1/x")
    assert work is not None
    assert work.title == "Seed paper"
    assert work.openalex_id == "https://openalex.org/W1"
    assert "doi:" in work.canonical_id


def test_references_walks_referenced_works() -> None:
    fake = FakeTransport()
    # OpenAlex's API takes the bare W-id without the `openalex:` prefix —
    # _url_for_id strips it before issuing the GET.
    fake.add_json(
        "/works/W1",
        _work_doc("https://openalex.org/W1", "Seed", refs=["W2", "W3"]),
    )
    fake.add_json("/works/W2", _work_doc("https://openalex.org/W2", "Ref one"))
    fake.add_json("/works/W3", _work_doc("https://openalex.org/W3", "Ref two"))
    bb = OpenAlexBackbone(transport=fake)
    refs = bb.references("openalex:W1")
    titles = [r.title for r in refs]
    assert titles == ["Ref one", "Ref two"]


def test_cited_by_uses_filter_search() -> None:
    fake = FakeTransport()
    fake.add_json(
        "api.openalex.org/works",
        {
            "results": [
                _work_doc("https://openalex.org/W9", "Citing paper one"),
                _work_doc("https://openalex.org/W10", "Citing paper two"),
            ]
        },
    )
    bb = OpenAlexBackbone(transport=fake)
    cit = bb.cited_by("openalex:W1", limit=10)
    assert {w.title for w in cit} == {"Citing paper one", "Citing paper two"}
    # The cited_by call must have used a `cites:` filter.
    last_url, last_params = fake.calls[-1]
    assert last_params is not None
    assert "cites:" in last_params.get("filter", "")
