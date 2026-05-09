"""Tools for the ``program-init`` skill."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from polaris_core.memory import (
    EdgeKind,
    NodeKind,
    ProgramGraph,
    ResearchWiki,
)
from polaris_core.permissions import ActionKind, ResearchAction
from polaris_core.tools import Tool, ToolError


@dataclass
class InitWorkspace:
    graph: ProgramGraph
    wiki: ResearchWiki
    program_dir: Path
    program_id: str = ""

    @classmethod
    def open(cls, program_dir: Path | str) -> InitWorkspace:
        program_dir = Path(program_dir)
        return cls(
            graph=ProgramGraph(program_dir),
            wiki=ResearchWiki(program_dir),
            program_dir=program_dir,
        )

    @property
    def config_path(self) -> Path:
        return self.program_dir / "polaris-config.json"

    def write_config(self, payload: dict[str, Any]) -> None:
        self.config_path.write_text(
            json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8"
        )

    def read_config(self) -> dict[str, Any]:
        if not self.config_path.exists():
            return {}
        return json.loads(self.config_path.read_text(encoding="utf-8"))


_WS: InitWorkspace | None = None


def set_workspace(ws: InitWorkspace) -> None:
    global _WS
    _WS = ws


def get_workspace() -> InitWorkspace:
    if _WS is None:
        raise ToolError("program-init: workspace not configured")
    return _WS


class InitProgramTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "init_program",
            "Initialise the Program graph node and overview wiki page.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        program_id = arguments.get("program_id", "program")
        title = arguments.get("title", "")
        scope = arguments.get("scope", "")
        budget = float(arguments.get("budget_usd", 0.0))
        sponsor = arguments.get("sponsor", "")
        if not isinstance(title, str) or not title.strip():
            raise ToolError("init_program: 'title' required")
        if not isinstance(scope, str) or not scope.strip():
            raise ToolError("init_program: 'scope' required")
        ws.program_id = program_id
        if not ws.graph.has(program_id):
            ws.graph.add_node(
                program_id,
                NodeKind.PROGRAM,
                title=title,
                data={
                    "scope": scope,
                    "budget_usd": budget,
                    "sponsor": sponsor,
                },
            )
        body = (
            f"# {title}\n\n"
            f"**Sponsor:** {sponsor or '(unspecified)'}\n\n"
            f"**Budget cap:** ${budget:.2f}\n\n"
            f"## Scope\n\n{scope}\n"
        )
        ws.wiki.write(
            title=title,
            slug="program-overview",
            body=body,
            tags=["program", "overview"],
            sources=[f"program_graph:{program_id}"],
        )
        ws.write_config(
            {
                "program_id": program_id,
                "title": title,
                "sponsor": sponsor,
                "budget_usd": budget,
                "warn_at_pct": 0.8,
            }
        )
        return f"program initialised: {program_id} (budget=${budget:.2f})"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary="initialise program",
            target="program_dir",
        )


class AddQuestionTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "add_question",
            "Add a Question graph node, attached to the program by default.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        question_id = arguments.get("question_id", "")
        text = arguments.get("text", "")
        parent_id = arguments.get("parent_id", ws.program_id or "program")
        if not isinstance(question_id, str) or not question_id:
            raise ToolError("add_question: 'question_id' required")
        if not isinstance(text, str) or not text.strip():
            raise ToolError("add_question: 'text' required")
        node_id = f"question:{question_id}"
        if not ws.graph.has(node_id):
            ws.graph.add_node(
                node_id,
                NodeKind.QUESTION,
                title=text[:80],
                data={"text": text},
            )
            if ws.graph.has(parent_id):
                ws.graph.add_edge(parent_id, node_id, EdgeKind.MOTIVATES)
        return f"question added: {question_id}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary="add question",
        )


class AddTaskTool(Tool):
    def __init__(self) -> None:
        super().__init__("add_task", "Add a Task graph node.")

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        task_id = arguments.get("task_id", "")
        title = arguments.get("title", "")
        summary = arguments.get("summary", "")
        parent_id = arguments.get("parent_id", ws.program_id or "program")
        if not isinstance(task_id, str) or not task_id:
            raise ToolError("add_task: 'task_id' required")
        if not isinstance(title, str) or not title.strip():
            raise ToolError("add_task: 'title' required")
        node_id = f"task:{task_id}"
        if not ws.graph.has(node_id):
            ws.graph.add_node(
                node_id,
                NodeKind.TASK,
                title=title,
                data={"summary": summary, "status": "open"},
            )
            if ws.graph.has(parent_id):
                ws.graph.add_edge(parent_id, node_id, EdgeKind.MOTIVATES)
        return f"task added: {task_id}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary="add task",
        )


class SetBudgetCapTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "set_budget_cap",
            "Record the per-program USD budget cap and warn threshold.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        usd = arguments.get("usd")
        warn_at = arguments.get("warn_at_pct", 0.8)
        if not isinstance(usd, (int, float)) or float(usd) <= 0:
            raise ToolError("set_budget_cap: 'usd' must be positive")
        if not isinstance(warn_at, (int, float)) or not 0 < float(warn_at) <= 1.0:
            raise ToolError("set_budget_cap: 'warn_at_pct' must be in (0, 1]")
        cfg = ws.read_config()
        cfg["budget_usd"] = float(usd)
        cfg["warn_at_pct"] = float(warn_at)
        ws.write_config(cfg)
        return f"budget cap set: ${usd:.2f} (warn @ {warn_at:.0%})"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary="set budget cap",
            target="polaris-config.json",
        )
