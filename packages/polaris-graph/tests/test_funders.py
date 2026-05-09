"""Funding-registry / COI tests (P27)."""
from __future__ import annotations

from polaris_graph import Funder, FundingLink, FundingRegistry


def test_funders_for_doi(tmp_path) -> None:
    reg = FundingRegistry(funders_path=tmp_path / "f.jsonl", links_path=tmp_path / "l.jsonl")
    reg.add_funder(Funder(funder_id="100000001", name="NSF"))
    reg.add_link(FundingLink(work_doi="10.1/x", funder_id="100000001"))
    funders = reg.funders_for_doi("10.1/x")
    assert len(funders) == 1
    assert funders[0].name == "NSF"


def test_conflicts_detects_shared_funder(tmp_path) -> None:
    reg = FundingRegistry(funders_path=tmp_path / "f.jsonl", links_path=tmp_path / "l.jsonl")
    reg.add_funder(Funder(funder_id="F1", name="NSF"))
    reg.add_funder(Funder(funder_id="F2", name="NIH"))
    reg.add_link(FundingLink(work_doi="10.1/cited", funder_id="F1"))
    reg.add_link(FundingLink(work_doi="10.1/cited", funder_id="F2"))
    # Author has been funded by F1 on prior work.
    coi = reg.conflicts(
        author_funders_by_doi={"10.1/author-prior": ["F1"]},
        cited_dois=["10.1/cited"],
    )
    assert ("10.1/cited", "F1") in coi
    assert all(fid != "F2" for _, fid in coi)


def test_conflicts_empty_when_no_overlap(tmp_path) -> None:
    reg = FundingRegistry(funders_path=tmp_path / "f.jsonl", links_path=tmp_path / "l.jsonl")
    reg.add_funder(Funder(funder_id="F1", name="NSF"))
    reg.add_link(FundingLink(work_doi="10.1/cited", funder_id="F1"))
    coi = reg.conflicts(
        author_funders_by_doi={"10.1/author-prior": ["F2"]},
        cited_dois=["10.1/cited"],
    )
    assert coi == []
