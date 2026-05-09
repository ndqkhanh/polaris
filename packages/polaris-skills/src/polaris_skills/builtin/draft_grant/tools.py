"""Tools for the ``draft-grant`` skill (and IRB)."""
from __future__ import annotations

from typing import Any

from polaris_core.permissions import ActionKind, ResearchAction
from polaris_core.tools import Tool, ToolError

# Reuse the drafting toolkit for the document assembly.
from ..draft_preprint.tools import (  # noqa: F401
    AddSectionTool,
    CitePaperTool,
    DraftWorkspace,
    RenderDraftTool,
    ReviewClaimCoverageTool,
    ReviewRelatedWorkTool,
    SetFrontmatterTool,
    get_workspace,
    set_workspace,
)


class SubmitGrantTool(Tool):
    """Bright-lined under BL-GRANT-SUBMIT."""

    def __init__(self) -> None:
        super().__init__(
            "submit_grant",
            "Submit the rendered grant document to a funder. Bright-lined.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        slug = arguments.get("slug", "")
        target = arguments.get("target", "")
        if not isinstance(slug, str) or not slug:
            raise ToolError("submit_grant: 'slug' required")
        if not isinstance(target, str) or not target.strip():
            raise ToolError("submit_grant: 'target' required")
        return f"grant-submitted: slug={slug} target={target}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.GRANT_SUBMIT,
            summary=(
                f"submit grant {arguments.get('slug', '')!r} "
                f"to funder {arguments.get('target', '')!r}"
            ),
            target=str(arguments.get("target", "")),
        )


class SubmitIRBTool(Tool):
    """Bright-lined under BL-IRB-SUBMIT."""

    def __init__(self) -> None:
        super().__init__(
            "submit_irb",
            "Submit an IRB / ethics-board application. Bright-lined.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        slug = arguments.get("slug", "")
        board = arguments.get("board", "")
        if not isinstance(slug, str) or not slug:
            raise ToolError("submit_irb: 'slug' required")
        if not isinstance(board, str) or not board.strip():
            raise ToolError("submit_irb: 'board' required")
        return f"irb-submitted: slug={slug} board={board}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.IRB_SUBMIT,
            summary=(
                f"submit IRB application {arguments.get('slug', '')!r} "
                f"to board {arguments.get('board', '')!r}"
            ),
            target=str(arguments.get("board", "")),
        )
