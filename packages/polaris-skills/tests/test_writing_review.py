"""Phase 3: review-* skill tests."""
from __future__ import annotations

from pathlib import Path

from polaris_core.memory import (
    Evidence,
    NodeKind,
    ProgramGraph,
    ProvenanceLedger,
)
from polaris_skills.writing import (
    Citation,
    Document,
    DocumentSection,
    review_anonymity,
    review_claim_coverage,
    review_related_work,
)


def _doc(claim_ids=("c-1",), citation_keys=("vaswani2017",)) -> Document:
    return Document(
        title="T",
        abstract="A",
        sections=(
            DocumentSection(
                heading="Intro",
                body="we cite vaswani 2017 and emit claim c-1",
                citation_keys=citation_keys,
                claim_ids=claim_ids,
            ),
        ),
        citations=(
            Citation(key="vaswani2017", text="Attention is all you need."),
        ),
        authors=("Alice",),
    )


def test_review_anonymity_clean_when_anonymised(tmp_path: Path) -> None:
    del tmp_path
    report = review_anonymity(_doc())
    # the body itself is clean ("Alice" appears in the authors block but is anonymised)
    assert report.is_clean


def test_review_anonymity_flags_email_in_body() -> None:
    doc = Document(
        title="t",
        abstract="",
        sections=(
            DocumentSection(heading="x", body="contact me at me@x.com"),
        ),
        authors=("X",),
    )
    report = review_anonymity(doc)
    assert not report.is_clean
    assert any(v.kind == "email_address" for v in report.violations)


def test_review_claim_coverage_complete_when_all_emitted_referenced(
    tmp_path: Path,
) -> None:
    led = ProvenanceLedger(tmp_path)
    led.append(
        claim_id="c-1",
        text="claim c-1 about cite vaswani",
        emitted_by="m",
        evidence=[Evidence(kind="paper", locator="paper:vaswani2017")],
    )
    report = review_claim_coverage(_doc(claim_ids=("c-1",)), led)
    assert report.is_complete
    assert report.cited_claim_ids == ("c-1",)


def test_review_claim_coverage_missing(tmp_path: Path) -> None:
    led = ProvenanceLedger(tmp_path)
    for cid in ("c-1", "c-2"):
        led.append(
            claim_id=cid,
            text=f"claim {cid}",
            emitted_by="m",
            evidence=[Evidence(kind="paper", locator="p:1")],
        )
    report = review_claim_coverage(_doc(claim_ids=("c-1",)), led)
    assert not report.is_complete
    assert report.missing_claim_ids == ("c-2",)


def test_review_related_work_grounded(tmp_path: Path) -> None:
    g = ProgramGraph(tmp_path)
    g.add_node("paper:vaswani2017", NodeKind.PAPER, title="Attention")
    report = review_related_work(_doc(), g)
    assert report.is_grounded


def test_review_related_work_missing(tmp_path: Path) -> None:
    g = ProgramGraph(tmp_path)  # no paper nodes
    report = review_related_work(_doc(), g)
    assert not report.is_grounded
    assert report.missing_keys == ("vaswani2017",)
