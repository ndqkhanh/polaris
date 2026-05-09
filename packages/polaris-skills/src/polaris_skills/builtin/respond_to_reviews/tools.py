"""Tools for the ``respond-to-reviews`` skill."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from polaris_core.memory import (
    NodeKind,
    ProgramGraph,
    ResearchWiki,
)
from polaris_core.permissions import ActionKind, ResearchAction
from polaris_core.tools import Tool, ToolError

_ACTION_TAKEN = frozenset({"accept", "reject_with_rationale", "defer"})
_SEVERITY = frozenset({"low", "medium", "high", "critical"})


@dataclass
class ReviewComment:
    comment_id: str
    reviewer: str
    severity: str
    text: str
    response: str = ""
    action_taken: str = ""
    evidence_locator: str = ""

    @property
    def is_resolved(self) -> bool:
        return self.action_taken != ""


@dataclass
class ReviewWorkspace:
    graph: ProgramGraph
    wiki: ResearchWiki
    comments: dict[str, ReviewComment] = field(default_factory=dict)

    @classmethod
    def open(cls, program_dir: Path | str) -> ReviewWorkspace:
        return cls(graph=ProgramGraph(program_dir), wiki=ResearchWiki(program_dir))


_WS: ReviewWorkspace | None = None


def set_workspace(ws: ReviewWorkspace) -> None:
    global _WS
    _WS = ws


def get_workspace() -> ReviewWorkspace:
    if _WS is None:
        raise ToolError("respond-to-reviews: workspace not configured")
    return _WS


class RecordCommentTool(Tool):
    def __init__(self) -> None:
        super().__init__("record_comment", "Add a reviewer comment to the log.")

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        cid = arguments.get("comment_id", "")
        reviewer = arguments.get("reviewer", "")
        severity = arguments.get("severity", "medium")
        text = arguments.get("text", "")
        if not isinstance(cid, str) or not cid:
            raise ToolError("record_comment: 'comment_id' required")
        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ToolError("record_comment: 'reviewer' required")
        if severity not in _SEVERITY:
            raise ToolError(f"record_comment: 'severity' must be one of {sorted(_SEVERITY)}")
        if not isinstance(text, str) or not text.strip():
            raise ToolError("record_comment: 'text' required")
        ws.comments[cid] = ReviewComment(
            comment_id=cid, reviewer=reviewer, severity=severity, text=text
        )
        node_id = f"task:review:{cid}"
        if not ws.graph.has(node_id):
            ws.graph.add_node(
                node_id,
                NodeKind.TASK,
                title=f"reviewer {reviewer}: {text[:60]}",
                data={
                    "kind": "review_response",
                    "severity": severity,
                    "status": "open",
                },
            )
        return f"comment recorded: {cid} ({severity})"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary="record reviewer comment",
        )


class RespondToCommentTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "respond_to_comment", "Record the author response for one comment."
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        cid = arguments.get("comment_id", "")
        response_text = arguments.get("response_text", "")
        action_taken = arguments.get("action_taken", "")
        evidence = arguments.get("evidence_locator", "")
        if cid not in ws.comments:
            raise ToolError(f"respond_to_comment: unknown comment {cid!r}")
        if action_taken not in _ACTION_TAKEN:
            raise ToolError(
                f"respond_to_comment: 'action_taken' must be one of {sorted(_ACTION_TAKEN)}"
            )
        if not isinstance(response_text, str) or not response_text.strip():
            raise ToolError("respond_to_comment: 'response_text' required")
        if not isinstance(evidence, str) or not evidence.strip():
            raise ToolError("respond_to_comment: 'evidence_locator' required")
        comment = ws.comments[cid]
        comment.response = response_text
        comment.action_taken = action_taken
        comment.evidence_locator = evidence
        ws.graph.update_node(
            f"task:review:{cid}",
            data={
                "status": "closed",
                "action_taken": action_taken,
                "evidence_locator": evidence,
            },
        )
        return f"response recorded: {cid} -> {action_taken}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary="record reviewer response",
        )


class RenderResponseLetterTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "render_response_letter",
            "Render a markdown response letter to the wiki.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        slug = arguments.get("slug", "")
        if not isinstance(slug, str) or not slug:
            raise ToolError("render_response_letter: 'slug' required")
        unresolved = [c for c in ws.comments.values() if not c.is_resolved]
        if unresolved:
            raise ToolError(
                f"render_response_letter: {len(unresolved)} comments unresolved "
                f"({[c.comment_id for c in unresolved][:5]}...)"
            )
        lines = ["# Response to Reviewers", ""]
        for cid, c in sorted(ws.comments.items()):
            lines.extend(
                [
                    f"## Reviewer {c.reviewer} — comment {cid} ({c.severity})",
                    "",
                    f"> {c.text.strip()}",
                    "",
                    f"**Action:** `{c.action_taken}`",
                    "",
                    c.response.strip(),
                    "",
                    f"_Evidence:_ `{c.evidence_locator}`",
                    "",
                ]
            )
        ws.wiki.write(
            title="Response to Reviewers",
            slug=f"response-{slug}",
            body="\n".join(lines).rstrip() + "\n",
            tags=["response-to-reviews"],
        )
        return f"response letter written: response-{slug}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary=f"render response letter {arguments.get('slug', '')!r}",
        )
