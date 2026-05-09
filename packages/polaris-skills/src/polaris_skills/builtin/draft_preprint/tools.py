"""Tools for the ``draft-preprint`` skill (and friends).

The same tool set is reused by ``draft-blog-post`` and
``draft-talk-outline`` — only the SKILL.md tagline differs. The
reviewer skills (``review-*``) call the pure-function entry points in
:mod:`polaris_skills.writing.review` directly, so they don't need their
own runtime tools.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from polaris_core.memory import (
    EdgeKind,
    NodeKind,
    ProgramGraph,
    ProvenanceLedger,
    ResearchWiki,
)
from polaris_core.permissions import ActionKind, ResearchAction
from polaris_core.tools import Tool, ToolError

from ...writing.documents import Citation, Document, DocumentSection, render_markdown
from ...writing.review import (
    review_anonymity,
    review_claim_coverage,
    review_related_work,
)


@dataclass
class DraftWorkspace:
    """In-memory scratch for the active draft."""

    graph: ProgramGraph
    wiki: ResearchWiki
    ledger: ProvenanceLedger
    title: str = "Untitled"
    abstract: str = ""
    authors: tuple[str, ...] = field(default_factory=tuple)
    venue: str = ""
    sections: list[DocumentSection] = field(default_factory=list)
    citations: dict[str, Citation] = field(default_factory=dict)

    @classmethod
    def open(cls, program_dir: Path | str) -> DraftWorkspace:
        return cls(
            graph=ProgramGraph(program_dir),
            wiki=ResearchWiki(program_dir),
            ledger=ProvenanceLedger(program_dir),
        )

    def to_document(self) -> Document:
        return Document(
            title=self.title,
            abstract=self.abstract,
            sections=tuple(self.sections),
            citations=tuple(self.citations.values()),
            authors=self.authors,
            venue=self.venue,
        )


_WS: DraftWorkspace | None = None


def set_workspace(ws: DraftWorkspace) -> None:
    global _WS
    _WS = ws


def get_workspace() -> DraftWorkspace:
    if _WS is None:
        raise ToolError(
            "drafting: workspace not configured. "
            "Call set_workspace() first."
        )
    return _WS


# --- frontmatter ---------------------------------------------------------


class SetFrontmatterTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "set_frontmatter",
            "Set title / abstract / authors / venue for the active draft.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        title = arguments.get("title", "")
        if not isinstance(title, str) or not title.strip():
            raise ToolError("set_frontmatter: 'title' required")
        ws.title = title
        ws.abstract = str(arguments.get("abstract", ""))
        ws.authors = tuple(arguments.get("authors", ()) or ())
        ws.venue = str(arguments.get("venue", ""))
        return f"frontmatter set: {title}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return None  # in-memory only


# --- add section ---------------------------------------------------------


class AddSectionTool(Tool):
    def __init__(self) -> None:
        super().__init__("add_section", "Append a section to the active draft.")

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        heading = arguments.get("heading", "")
        body = arguments.get("body", "")
        if not isinstance(heading, str) or not heading.strip():
            raise ToolError("add_section: 'heading' required")
        if not isinstance(body, str) or not body.strip():
            raise ToolError("add_section: 'body' required")
        ws.sections.append(
            DocumentSection(
                heading=heading,
                body=body,
                citation_keys=tuple(arguments.get("citation_keys", ()) or ()),
                claim_ids=tuple(arguments.get("claim_ids", ()) or ()),
            )
        )
        return f"section added: {heading}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return None


# --- cite paper ----------------------------------------------------------


class CitePaperTool(Tool):
    def __init__(self) -> None:
        super().__init__("cite_paper", "Register a bibliography entry + Paper graph node.")

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        key = arguments.get("key", "")
        text = arguments.get("text", "")
        locator = arguments.get("locator", "")
        if not isinstance(key, str) or not key:
            raise ToolError("cite_paper: 'key' required")
        if not isinstance(text, str) or not text.strip():
            raise ToolError("cite_paper: 'text' required")
        ws.citations[key] = Citation(key=key, text=text, locator=str(locator))
        node_id = f"paper:{key}"
        if not ws.graph.has(node_id):
            ws.graph.add_node(
                node_id,
                NodeKind.PAPER,
                title=text[:80],
                data={"key": key, "locator": locator},
            )
        return f"cited: {key}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary="add Paper node",
            target="program_graph",
        )


# --- render draft --------------------------------------------------------


class RenderDraftTool(Tool):
    def __init__(self) -> None:
        super().__init__("render_draft", "Write the assembled draft to the wiki.")

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        slug = arguments.get("slug", "")
        if not isinstance(slug, str) or not slug:
            raise ToolError("render_draft: 'slug' required")
        body = render_markdown(ws.to_document())
        page = ws.wiki.write(
            title=ws.title,
            slug=slug,
            body=body,
            tags=["draft", "preprint"],
            sources=[
                f"program_graph:claim:{cid}"
                for cid in ws.to_document().referenced_claim_ids()
            ],
        )
        # Link claims → draft as supports edges
        draft_node = f"artifact:draft:{slug}"
        if not ws.graph.has(draft_node):
            ws.graph.add_node(
                draft_node,
                NodeKind.ARTIFACT,
                title=f"Draft: {ws.title}",
                data={"slug": slug, "venue": ws.venue},
            )
        for cid in ws.to_document().referenced_claim_ids():
            cnode = f"claim:{cid}"
            if ws.graph.has(cnode):
                ws.graph.add_edge(cnode, draft_node, EdgeKind.SUPPORTS)
        return f"draft rendered: wiki:{page.slug}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary=f"render draft {arguments.get('slug', '')!r}",
            target=arguments.get("slug", ""),
        )


# --- review check --------------------------------------------------------


class ReviewAnonymityTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "review_anonymity_check",
            "Run the anonymity scanner over the current draft.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        report = review_anonymity(
            ws.to_document(),
            forbidden_authors=tuple(arguments.get("forbidden_authors", ()) or ()),
            forbidden_institutions=tuple(
                arguments.get("forbidden_institutions", ()) or ()
            ),
        )
        if report.is_clean:
            return "anonymity-clean"
        kinds = sorted({v.kind for v in report.violations})
        raise ToolError(
            f"anonymity violations detected ({len(report.violations)}): {kinds}"
        )

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return None  # pure inspection


class ReviewClaimCoverageTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "review_claim_coverage_check",
            "Verify every emitted claim is referenced in the draft.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        del arguments
        ws = get_workspace()
        report = review_claim_coverage(ws.to_document(), ws.ledger)
        if report.is_complete:
            return f"coverage-complete (score={report.coverage_score:.3f})"
        raise ToolError(
            f"claim-coverage incomplete: {len(report.missing_claim_ids)} "
            f"emitted claims unreferenced ({report.missing_claim_ids[:5]}...)"
        )

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return None


class ReviewRelatedWorkTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "review_related_work_check",
            "Verify every citation has a Paper graph node.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        del arguments
        ws = get_workspace()
        report = review_related_work(ws.to_document(), ws.graph)
        if report.is_grounded:
            return f"related-work-grounded ({len(report.cited_keys)} citations)"
        raise ToolError(
            f"related-work incomplete: {len(report.missing_keys)} "
            f"citations have no Paper node ({report.missing_keys[:5]}...)"
        )

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return None


# --- submit (bright-lined) ----------------------------------------------


class SubmitPreprintTool(Tool):
    """Submit-to-arXiv shaped tool — bright-lined."""

    def __init__(self) -> None:
        super().__init__(
            "submit_preprint",
            "Submit the rendered draft to a public preprint server. Bright-lined.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        slug = arguments.get("slug", "")
        target = arguments.get("target", "arxiv")
        if not isinstance(slug, str) or not slug:
            raise ToolError("submit_preprint: 'slug' required")
        # In a real impl, this would call the venue's submit API. We
        # leave the side effect to be mocked out at test time.
        return f"submitted: slug={slug} target={target}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.PUBLISH_PREPRINT,
            summary=(
                f"submit draft {arguments.get('slug', '')!r} "
                f"to {arguments.get('target', 'arxiv')}"
            ),
            target=str(arguments.get("target", "arxiv")),
        )


class SubmitVenueTool(Tool):
    """Conference / journal submission — bright-lined under BL-PUBLISH-VENUE."""

    def __init__(self) -> None:
        super().__init__(
            "submit_venue",
            "Submit the rendered draft to a peer-reviewed venue. Bright-lined.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        slug = arguments.get("slug", "")
        venue = arguments.get("venue", "")
        if not isinstance(slug, str) or not slug:
            raise ToolError("submit_venue: 'slug' required")
        if not isinstance(venue, str) or not venue.strip():
            raise ToolError("submit_venue: 'venue' required")
        return f"submitted: slug={slug} venue={venue}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.PUBLISH_VENUE,
            summary=(
                f"submit draft {arguments.get('slug', '')!r} "
                f"to venue {arguments.get('venue', '')!r}"
            ),
            target=str(arguments.get("venue", "")),
        )
