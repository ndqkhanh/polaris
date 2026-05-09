"""Tools for the ``idea-triage`` skill."""
from __future__ import annotations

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

_DECISION_VALUES = frozenset({"kill", "keep", "defer"})


@dataclass
class TriageScores:
    novelty: float | None = None
    novelty_rationale: str = ""
    novelty_prior_art: tuple[str, ...] = field(default_factory=tuple)
    feasibility: float | None = None
    feasibility_rationale: str = ""
    feasibility_blockers: tuple[str, ...] = field(default_factory=tuple)
    impact: float | None = None
    impact_rationale: str = ""

    def is_complete(self) -> bool:
        return None not in (self.novelty, self.feasibility, self.impact)

    def composite(self) -> float:
        if not self.is_complete():
            return 0.0
        # Equal-weight composite. Caller can tune later.
        return float((self.novelty + self.feasibility + self.impact) / 3.0)  # type: ignore[arg-type]


@dataclass
class TriageWorkspace:
    graph: ProgramGraph
    wiki: ResearchWiki
    ledger: ProvenanceLedger
    idea_id: str = ""
    statement: str = ""
    scores: TriageScores = field(default_factory=TriageScores)
    decision: str = ""

    @classmethod
    def open(cls, program_dir: Path | str) -> TriageWorkspace:
        return cls(
            graph=ProgramGraph(program_dir),
            wiki=ResearchWiki(program_dir),
            ledger=ProvenanceLedger(program_dir),
        )


_WS: TriageWorkspace | None = None


def set_workspace(ws: TriageWorkspace) -> None:
    global _WS
    _WS = ws


def get_workspace() -> TriageWorkspace:
    if _WS is None:
        raise ToolError("idea-triage: workspace not configured")
    return _WS


def _idea_node_id(idea_id: str) -> str:
    return f"idea:{idea_id}"


class RegisterIdeaTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "register_idea", "Record a candidate idea as an Idea graph node."
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        idea_id = arguments.get("idea_id", "")
        statement = arguments.get("statement", "")
        motivation = arguments.get("motivation", "")
        if not isinstance(idea_id, str) or not idea_id:
            raise ToolError("register_idea: 'idea_id' required")
        if not isinstance(statement, str) or not statement.strip():
            raise ToolError("register_idea: 'statement' required")
        ws.idea_id = idea_id
        ws.statement = statement
        node_id = _idea_node_id(idea_id)
        if not ws.graph.has(node_id):
            ws.graph.add_node(
                node_id,
                NodeKind.IDEA,
                title=statement[:80],
                data={"statement": statement, "motivation": motivation},
            )
        return f"idea registered: {idea_id}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary=f"register idea {arguments.get('idea_id', '')!r}",
        )


class ScoreNoveltyTool(Tool):
    def __init__(self) -> None:
        super().__init__("score_novelty", "Rate novelty in [0, 100] with prior-art keys.")

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        score = arguments.get("score")
        rationale = arguments.get("rationale", "")
        prior_art = tuple(arguments.get("prior_art_keys", ()) or ())
        if not isinstance(score, (int, float)) or not 0 <= float(score) <= 100:
            raise ToolError("score_novelty: 'score' must be in [0, 100]")
        if not isinstance(rationale, str) or not rationale.strip():
            raise ToolError("score_novelty: 'rationale' required")
        ws.scores.novelty = float(score)
        ws.scores.novelty_rationale = rationale
        ws.scores.novelty_prior_art = prior_art
        return f"novelty: {score}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return None


class ScoreFeasibilityTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "score_feasibility",
            "Rate feasibility in [0, 100] with concrete blockers.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        score = arguments.get("score")
        rationale = arguments.get("rationale", "")
        blockers = tuple(arguments.get("blockers", ()) or ())
        if not isinstance(score, (int, float)) or not 0 <= float(score) <= 100:
            raise ToolError("score_feasibility: 'score' must be in [0, 100]")
        if not isinstance(rationale, str) or not rationale.strip():
            raise ToolError("score_feasibility: 'rationale' required")
        ws.scores.feasibility = float(score)
        ws.scores.feasibility_rationale = rationale
        ws.scores.feasibility_blockers = blockers
        return f"feasibility: {score}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return None


class ScoreImpactTool(Tool):
    def __init__(self) -> None:
        super().__init__("score_impact", "Rate impact if true in [0, 100].")

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        score = arguments.get("score")
        rationale = arguments.get("rationale", "")
        if not isinstance(score, (int, float)) or not 0 <= float(score) <= 100:
            raise ToolError("score_impact: 'score' must be in [0, 100]")
        if not isinstance(rationale, str) or not rationale.strip():
            raise ToolError("score_impact: 'rationale' required")
        ws.scores.impact = float(score)
        ws.scores.impact_rationale = rationale
        return f"impact: {score}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return None


class DecideTriageTool(Tool):
    def __init__(self) -> None:
        super().__init__("decide_triage", "Record kill / keep / defer verdict.")

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        decision = str(arguments.get("decision", ""))
        rationale = str(arguments.get("rationale", ""))
        if decision not in _DECISION_VALUES:
            raise ToolError(
                f"decide_triage: 'decision' must be one of {sorted(_DECISION_VALUES)}"
            )
        if not rationale.strip():
            raise ToolError("decide_triage: 'rationale' required")
        if not ws.scores.is_complete():
            raise ToolError(
                "decide_triage: must have novelty, feasibility, impact scores first"
            )
        ws.decision = decision
        node_id = _idea_node_id(ws.idea_id)
        ws.graph.update_node(
            node_id,
            data={
                "decision": decision,
                "rationale": rationale,
                "novelty": ws.scores.novelty,
                "feasibility": ws.scores.feasibility,
                "impact": ws.scores.impact,
                "composite": ws.scores.composite(),
            },
        )
        body = (
            f"# Triage: {ws.idea_id}\n\n"
            f"**Statement:** {ws.statement}\n\n"
            f"**Decision:** `{decision}` (composite={ws.scores.composite():.1f})\n\n"
            f"## Novelty: {ws.scores.novelty}\n\n{ws.scores.novelty_rationale}\n\n"
            f"## Feasibility: {ws.scores.feasibility}\n\n"
            f"{ws.scores.feasibility_rationale}\n\n"
            f"## Impact: {ws.scores.impact}\n\n{ws.scores.impact_rationale}\n\n"
            f"## Final rationale\n\n{rationale}\n"
        )
        page = ws.wiki.write(
            title=f"Triage: {ws.idea_id}",
            slug=f"triage-{ws.idea_id}",
            body=body,
            tags=["idea-triage"],
            sources=[f"program_graph:{node_id}"],
        )
        # Also emit a claim about the decision (provenance-backed).
        claim_id = f"triage-{ws.idea_id}"
        ws.ledger.append(
            claim_id=claim_id,
            text=(
                f"Idea {ws.idea_id!r}: triage decision {decision!r} "
                f"(composite {ws.scores.composite():.1f})"
            ),
            emitted_by="idea-triage",
            evidence=[
                Evidence(kind="graph_node", locator=node_id),
                Evidence(kind="wiki", locator=page.slug),
            ],
            program_node_id=node_id,
        )
        # Add prior-art edges
        for key in ws.scores.novelty_prior_art:
            paper_id = f"paper:{key}"
            if not ws.graph.has(paper_id):
                ws.graph.add_node(
                    paper_id, NodeKind.PAPER, title=f"prior art: {key}",
                    data={"key": key},
                )
            ws.graph.add_edge(node_id, paper_id, EdgeKind.CITES)
        return f"decision: {decision} (composite={ws.scores.composite():.1f})"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary=f"triage decision {arguments.get('decision', '')!r}",
        )
