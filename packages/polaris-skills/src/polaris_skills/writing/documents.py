"""Document, Section, Citation dataclasses + a markdown renderer."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Citation:
    """One bibliography entry."""

    key: str            # e.g. "vaswani2017attention"
    text: str           # rendered citation block
    locator: str = ""   # graph node id or arXiv:... etc.


@dataclass(frozen=True)
class DocumentSection:
    """One section of a draft."""

    heading: str
    body: str
    citation_keys: tuple[str, ...] = field(default_factory=tuple)
    claim_ids: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class Document:
    """Frontmatter + ordered sections + bibliography."""

    title: str
    abstract: str
    sections: tuple[DocumentSection, ...]
    citations: tuple[Citation, ...] = field(default_factory=tuple)
    authors: tuple[str, ...] = field(default_factory=tuple)
    venue: str = ""
    embargo_keys: tuple[str, ...] = field(default_factory=tuple)
    """Citation keys whose source material is still embargoed."""

    def section(self, heading: str) -> DocumentSection:
        for s in self.sections:
            if s.heading == heading:
                return s
        raise KeyError(f"section {heading!r} not found")

    def referenced_claim_ids(self) -> tuple[str, ...]:
        out: list[str] = []
        for s in self.sections:
            out.extend(s.claim_ids)
        return tuple(out)

    def referenced_citation_keys(self) -> tuple[str, ...]:
        out: list[str] = []
        for s in self.sections:
            out.extend(s.citation_keys)
        return tuple(out)


def render_markdown(doc: Document, *, anonymise: bool = False) -> str:
    """Render the document as plain markdown.

    With ``anonymise=True`` the author list is replaced by ``[anonymised]``.
    Used by review-anonymity to verify the public-facing draft is clean.
    """
    lines = [f"# {doc.title}", ""]
    if doc.authors:
        if anonymise:
            lines.append("**Authors:** _[anonymised for review]_")
        else:
            lines.append(f"**Authors:** {', '.join(doc.authors)}")
        lines.append("")
    if doc.abstract:
        lines.append("## Abstract")
        lines.append("")
        lines.append(doc.abstract.strip())
        lines.append("")
    for section in doc.sections:
        lines.append(f"## {section.heading}")
        lines.append("")
        lines.append(section.body.strip())
        if section.citation_keys:
            lines.append("")
            lines.append(
                "_Cites:_ " + ", ".join(f"`{k}`" for k in section.citation_keys)
            )
        lines.append("")
    if doc.citations:
        lines.append("## References")
        lines.append("")
        for c in doc.citations:
            lines.append(f"- **{c.key}**: {c.text}  _(at {c.locator})_")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


__all__ = ["Citation", "Document", "DocumentSection", "render_markdown"]
