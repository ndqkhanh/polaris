"""Phase 3: Document + render_markdown tests."""
from __future__ import annotations

import pytest

from polaris_skills.writing import Citation, Document, DocumentSection, render_markdown


def _doc() -> Document:
    return Document(
        title="A Tiny Paper",
        abstract="We say a thing.",
        sections=(
            DocumentSection(
                heading="Intro",
                body="Hello there.",
                citation_keys=("smith2020",),
                claim_ids=("c-1",),
            ),
            DocumentSection(
                heading="Method",
                body="We did stuff.",
                claim_ids=("c-1", "c-2"),
            ),
        ),
        citations=(
            Citation(key="smith2020", text="Smith, A. (2020). Stuff.", locator="arXiv:2001"),
        ),
        authors=("Alice", "Bob"),
        venue="ICML",
    )


def test_document_section_lookup() -> None:
    d = _doc()
    assert d.section("Intro").body == "Hello there."
    with pytest.raises(KeyError):
        d.section("Missing")


def test_referenced_claim_ids_collects_in_order() -> None:
    d = _doc()
    assert d.referenced_claim_ids() == ("c-1", "c-1", "c-2")


def test_referenced_citation_keys() -> None:
    d = _doc()
    assert d.referenced_citation_keys() == ("smith2020",)


def test_render_markdown_includes_authors_and_references() -> None:
    body = render_markdown(_doc())
    assert "**Authors:** Alice, Bob" in body
    assert "## References" in body
    assert "smith2020" in body
    assert "## Intro" in body


def test_render_markdown_anonymise_hides_authors() -> None:
    body = render_markdown(_doc(), anonymise=True)
    assert "[anonymised for review]" in body
    assert "Alice" not in body and "Bob" not in body
