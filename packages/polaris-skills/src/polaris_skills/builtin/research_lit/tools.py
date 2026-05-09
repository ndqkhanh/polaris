"""Tools for the ``research-lit`` skill.

Phase 1f ships *deterministic* implementations backed by an in-memory
``LiteratureCorpus`` so the workflow can be exercised end-to-end without
network access. A future phase will swap the corpus for a real arxiv /
crossref / web-fetch backend by replacing the ``DEFAULT_CORPUS`` module
attribute (or by registering a corpus factory).

Every side-effecting tool reaches into a shared
``LitWorkspace`` (program graph + wiki + provenance ledger) injected at
session-construction time. Workspaces are *not* re-entrant — one per
program directory.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from polaris_core.memory import (
    EdgeKind,
    Evidence,
    NodeKind,
    ProgramGraph,
    ProvenanceLedger,
    ResearchWiki,
)
from polaris_core.permissions import ActionKind, ResearchAction
from polaris_core.tools import Tool, ToolError

# --- corpus + workspace --------------------------------------------------


@dataclass(frozen=True)
class CorpusPaper:
    """One paper in the deterministic corpus."""

    paper_id: str
    title: str
    body: str
    venue: str = ""
    year: int = 0


@dataclass
class LiteratureCorpus:
    """In-memory corpus exposed to the lit-survey tools."""

    papers: dict[str, CorpusPaper] = field(default_factory=dict)
    index: dict[str, list[str]] = field(default_factory=dict)
    """Maps lowercased query token -> list of paper ids."""

    def add(self, paper: CorpusPaper, terms: list[str] | None = None) -> None:
        self.papers[paper.paper_id] = paper
        for term in terms or []:
            self.index.setdefault(term.lower(), []).append(paper.paper_id)

    def search(self, query: str, *, limit: int = 5) -> list[CorpusPaper]:
        query_lc = query.lower()
        seen: set[str] = set()
        out: list[CorpusPaper] = []
        for term, ids in self.index.items():
            if term in query_lc:
                for pid in ids:
                    if pid in seen:
                        continue
                    seen.add(pid)
                    out.append(self.papers[pid])
        # Stable, deterministic order: by title.
        out.sort(key=lambda p: p.title)
        return out[:limit]


# Default corpus is empty. Programs (or tests) inject their own via
# ``set_corpus()`` before running tools.
DEFAULT_CORPUS = LiteratureCorpus()


def set_corpus(corpus: LiteratureCorpus) -> None:
    """Replace the module-level corpus. Tools read this on every call."""
    global DEFAULT_CORPUS
    DEFAULT_CORPUS = corpus


def get_corpus() -> LiteratureCorpus:
    return DEFAULT_CORPUS


@dataclass
class LitWorkspace:
    """Bundle of memory stores the lit-survey tools write into."""

    graph: ProgramGraph
    wiki: ResearchWiki
    ledger: ProvenanceLedger
    program_node_id: str = "program"
    question_node_id: str = ""

    @classmethod
    def open(cls, program_dir: Path | str) -> LitWorkspace:
        return cls(
            graph=ProgramGraph(program_dir),
            wiki=ResearchWiki(program_dir),
            ledger=ProvenanceLedger(program_dir),
        )

    def ensure_program_node(self, title: str = "Research Program") -> None:
        if not self.graph.has(self.program_node_id):
            self.graph.add_node(
                self.program_node_id, NodeKind.PROGRAM, title=title
            )


# Module-level workspace used by the tools. Set by ``set_workspace`` or
# the ``run_lit_survey`` orchestrator before tool dispatch.
_WORKSPACE: LitWorkspace | None = None


def set_workspace(ws: LitWorkspace) -> None:
    global _WORKSPACE
    _WORKSPACE = ws


def get_workspace() -> LitWorkspace:
    if _WORKSPACE is None:
        raise ToolError(
            "research-lit: workspace not configured. Call set_workspace() "
            "(or run via polaris_skills.workflows.lit_survey.run) first."
        )
    return _WORKSPACE


# --- helpers -------------------------------------------------------------


def _sha256(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]


def _paper_node_id(paper_id: str) -> str:
    return f"paper:{paper_id}"


def _question_node_id(question: str) -> str:
    return "question:" + _sha256(question)[7:23]


# --- tools ---------------------------------------------------------------


class LitSearchTool(Tool):
    """Search the corpus for papers relevant to a query."""

    def __init__(self) -> None:
        super().__init__(
            "lit_search",
            "Search the literature corpus for papers matching a query.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        query = arguments.get("query", "")
        if not isinstance(query, str) or not query.strip():
            raise ToolError("lit_search: 'query' must be a non-empty string")
        limit = int(arguments.get("limit", 5))
        ws.ensure_program_node()
        q_id = _question_node_id(query)
        ws.question_node_id = q_id
        if not ws.graph.has(q_id):
            ws.graph.add_node(q_id, NodeKind.QUESTION, title=query)
            ws.graph.add_edge(ws.program_node_id, q_id, EdgeKind.MOTIVATES)
        hits = get_corpus().search(query, limit=limit)
        for paper in hits:
            pid = _paper_node_id(paper.paper_id)
            if not ws.graph.has(pid):
                ws.graph.add_node(
                    pid,
                    NodeKind.PAPER,
                    title=paper.title,
                    data={
                        "paper_id": paper.paper_id,
                        "venue": paper.venue,
                        "year": paper.year,
                    },
                )
                ws.graph.add_edge(q_id, pid, EdgeKind.CITES)
        if not hits:
            return f"lit_search: 0 hits for {query!r}"
        return "lit_search hits: " + ", ".join(
            f"{p.paper_id} ({p.title!r})" for p in hits
        )


class LitFetchTool(Tool):
    """Fetch the body of one paper from the corpus."""

    def __init__(self) -> None:
        super().__init__(
            "lit_fetch", "Fetch the body of one paper from the corpus."
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        paper_id = arguments.get("paper_id", "")
        if not isinstance(paper_id, str) or not paper_id:
            raise ToolError("lit_fetch: 'paper_id' must be a non-empty string")
        paper = get_corpus().papers.get(paper_id)
        if paper is None:
            raise ToolError(f"lit_fetch: unknown paper_id {paper_id!r}")
        body_hash = _sha256(paper.body)
        ws.graph.update_node(
            _paper_node_id(paper_id),
            data={"body_hash": body_hash, "body_chars": len(paper.body)},
        )
        return paper.body

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.NET_GET,
            summary=f"fetch paper {arguments.get('paper_id', '')!r}",
            target=arguments.get("paper_id", ""),
        )


class LitSummariseTool(Tool):
    """Write a per-paper summary to the wiki."""

    def __init__(self) -> None:
        super().__init__(
            "lit_summarise",
            "Write a per-paper summary to the research wiki.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        paper_id = arguments.get("paper_id", "")
        summary = arguments.get("summary", "")
        if not isinstance(paper_id, str) or not paper_id:
            raise ToolError("lit_summarise: 'paper_id' required")
        if not isinstance(summary, str) or not summary.strip():
            raise ToolError("lit_summarise: 'summary' must be non-empty")
        paper = get_corpus().papers.get(paper_id)
        if paper is None:
            raise ToolError(
                f"lit_summarise: unknown paper_id {paper_id!r}"
            )
        page = ws.wiki.write(
            title=f"Summary: {paper.title}",
            body=summary,
            tags=["lit-survey", "summary"],
            sources=[f"program_graph:{_paper_node_id(paper_id)}"],
        )
        return f"summary written: wiki:{page.slug}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary=f"write summary for paper {arguments.get('paper_id', '')!r}",
            target=arguments.get("paper_id", ""),
        )


class LitSynthesiseTool(Tool):
    """Write a cross-paper synthesis page."""

    def __init__(self) -> None:
        super().__init__(
            "lit_synthesize",
            "Write a cross-paper synthesis page summarising the survey.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        paper_ids = arguments.get("paper_ids", [])
        synthesis = arguments.get("synthesis", "")
        if not isinstance(paper_ids, list) or not paper_ids:
            raise ToolError("lit_synthesize: 'paper_ids' must be a non-empty list")
        if not isinstance(synthesis, str) or not synthesis.strip():
            raise ToolError("lit_synthesize: 'synthesis' must be non-empty")
        if not ws.question_node_id:
            raise ToolError("lit_synthesize: no question in workspace; run lit_search first")
        page = ws.wiki.write(
            title=f"Synthesis: {ws.graph.get(ws.question_node_id).title}",
            body=synthesis,
            tags=["lit-survey", "synthesis"],
            sources=[f"program_graph:{_paper_node_id(pid)}" for pid in paper_ids],
        )
        return f"synthesis written: wiki:{page.slug}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary="write synthesis page",
            target="synthesis",
        )


class LitEmitClaimTool(Tool):
    """Append a claim with full provenance to the ledger."""

    def __init__(self) -> None:
        super().__init__(
            "lit_emit_claim",
            "Emit a claim, recording it in the provenance ledger and graph.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        claim_id = arguments.get("claim_id", "")
        text = arguments.get("text", "")
        evidence_paper_ids = arguments.get("evidence_paper_ids", [])
        if not isinstance(claim_id, str) or not claim_id:
            raise ToolError("lit_emit_claim: 'claim_id' required")
        if not isinstance(text, str) or not text.strip():
            raise ToolError("lit_emit_claim: 'text' must be non-empty")
        if not isinstance(evidence_paper_ids, list) or not evidence_paper_ids:
            raise ToolError(
                "lit_emit_claim: 'evidence_paper_ids' must be a non-empty list"
            )
        # Build evidence records pointing back to Paper graph nodes.
        evidence: list[Evidence] = []
        for pid in evidence_paper_ids:
            paper = get_corpus().papers.get(pid)
            if paper is None:
                raise ToolError(
                    f"lit_emit_claim: unknown evidence paper_id {pid!r}"
                )
            evidence.append(
                Evidence(
                    kind="paper",
                    locator=_paper_node_id(pid),
                    hash=_sha256(paper.body),
                )
            )
        # Add a Claim node + supports edges to each cited paper.
        claim_node_id = f"claim:{claim_id}"
        if not ws.graph.has(claim_node_id):
            ws.graph.add_node(
                claim_node_id, NodeKind.CLAIM, title=text[:80], data={"text": text}
            )
        for pid in evidence_paper_ids:
            ws.graph.add_edge(
                _paper_node_id(pid), claim_node_id, EdgeKind.SUPPORTS
            )
        # Append the provenance row.
        ws.ledger.append(
            claim_id=claim_id,
            text=text,
            emitted_by=arguments.get("emitted_by", "research-lit"),
            evidence=evidence,
            program_node_id=claim_node_id,
        )
        return f"claim emitted: {claim_id} (evidence={len(evidence)})"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary=f"emit claim {arguments.get('claim_id', '')!r}",
            target=arguments.get("claim_id", ""),
        )
