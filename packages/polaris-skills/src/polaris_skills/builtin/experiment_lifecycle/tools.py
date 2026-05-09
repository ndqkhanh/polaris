"""Tools for the ``experiment-lifecycle`` skill.

A workspace bundles the program graph, wiki, ledger, and lab notebook;
tools read it via the module-level ``set_workspace`` getter (same
pattern as ``research-lit``).

These tools are deterministic — no real model training happens. The
workflow caller supplies measured ``metrics`` and ``artefact_hashes``
in tool arguments. A future phase swaps in a real trainer-MCP
adapter.
"""
from __future__ import annotations

from dataclasses import dataclass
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
from polaris_ops import LabNotebook


@dataclass
class ExperimentWorkspace:
    """Shared memory + notebook the experiment tools write into."""

    graph: ProgramGraph
    wiki: ResearchWiki
    ledger: ProvenanceLedger
    notebook: LabNotebook
    program_node_id: str = "program"
    experiment_id: str = ""

    @classmethod
    def open(cls, program_dir: Path | str) -> ExperimentWorkspace:
        return cls(
            graph=ProgramGraph(program_dir),
            wiki=ResearchWiki(program_dir),
            ledger=ProvenanceLedger(program_dir),
            notebook=LabNotebook(program_dir),
        )

    def ensure_program_node(self, title: str = "Research Program") -> None:
        if not self.graph.has(self.program_node_id):
            self.graph.add_node(
                self.program_node_id, NodeKind.PROGRAM, title=title
            )


_WS: ExperimentWorkspace | None = None


def set_workspace(ws: ExperimentWorkspace) -> None:
    global _WS
    _WS = ws


def get_workspace() -> ExperimentWorkspace:
    if _WS is None:
        raise ToolError(
            "experiment-lifecycle: workspace not configured. Call "
            "set_workspace() first (or run via "
            "polaris_skills.workflows.experiment.run)."
        )
    return _WS


def _exp_node_id(exp_id: str) -> str:
    return f"experiment:{exp_id}"


def _run_node_id(run_id: str) -> str:
    return f"result:{run_id}"


def _claim_node_id(claim_id: str) -> str:
    return f"claim:{claim_id}"


# --- design --------------------------------------------------------------


class DesignExperimentTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "design_experiment",
            "Create an Experiment node + design document in the wiki.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        exp_id = arguments.get("experiment_id", "")
        hypothesis = arguments.get("hypothesis", "")
        baselines = arguments.get("baselines", [])
        metric = arguments.get("metric", "accuracy")
        if not isinstance(exp_id, str) or not exp_id:
            raise ToolError("design_experiment: 'experiment_id' required")
        if not isinstance(hypothesis, str) or not hypothesis.strip():
            raise ToolError("design_experiment: 'hypothesis' required")
        if not isinstance(baselines, list) or not baselines:
            raise ToolError("design_experiment: 'baselines' must be a non-empty list")
        ws.ensure_program_node()
        ws.experiment_id = exp_id
        node_id = _exp_node_id(exp_id)
        if not ws.graph.has(node_id):
            ws.graph.add_node(
                node_id,
                NodeKind.EXPERIMENT,
                title=f"Experiment: {hypothesis[:60]}",
                data={
                    "hypothesis": hypothesis,
                    "baselines": baselines,
                    "metric": metric,
                },
            )
            ws.graph.add_edge(ws.program_node_id, node_id, EdgeKind.IMPLEMENTS)
        body = (
            f"# Experiment {exp_id}\n\n"
            f"**Hypothesis:** {hypothesis}\n\n"
            f"**Baselines:** {', '.join(b.get('name', '?') for b in baselines)}\n\n"
            f"**Metric:** `{metric}`\n\n"
            f"## Recipe\n\n```json\n{baselines}\n```\n"
        )
        page = ws.wiki.write(
            title=f"Design: {exp_id}",
            slug=f"design-{exp_id}",
            body=body,
            tags=["experiment", "design"],
            sources=[f"program_graph:{node_id}"],
        )
        return f"design written: wiki:{page.slug} (graph node {node_id})"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary=f"design experiment {arguments.get('experiment_id', '')!r}",
            target=arguments.get("experiment_id", ""),
        )


# --- open run ------------------------------------------------------------


class OpenRunTool(Tool):
    def __init__(self) -> None:
        super().__init__("open_run", "Open a lab-notebook entry for a run.")

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        run_id = arguments.get("run_id", "")
        recipe = arguments.get("recipe", {})
        code_commit = arguments.get("code_commit", "")
        if not isinstance(run_id, str) or not run_id:
            raise ToolError("open_run: 'run_id' required")
        if not isinstance(recipe, dict) or not recipe:
            raise ToolError("open_run: 'recipe' must be a non-empty object")
        record = ws.notebook.open_run(run_id, recipe, code_commit=code_commit)
        node_id = _run_node_id(run_id)
        if not ws.graph.has(node_id):
            ws.graph.add_node(
                node_id,
                NodeKind.RESULT,
                title=f"Run: {run_id}",
                data={
                    "run_id": run_id,
                    "recipe_hash": record.recipe_hash,
                    "code_commit": code_commit,
                    "status": "open",
                },
            )
            if ws.experiment_id:
                ws.graph.add_edge(
                    _exp_node_id(ws.experiment_id), node_id, EdgeKind.PRODUCES
                )
        return f"run opened: {run_id} (recipe {record.recipe_hash})"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        # Local compute that only writes lab-notebook rows; bridge stays out.
        del arguments
        return ResearchAction(
            kind=ActionKind.COMPUTE_LOCAL,
            summary="open lab-notebook run",
            target="lab_notebook",
        )


# --- record metrics ------------------------------------------------------


class RecordMetricsTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "record_metrics", "Close a run with measured metrics + artefact hashes."
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        run_id = arguments.get("run_id", "")
        metrics = arguments.get("metrics", {})
        artefacts = arguments.get("artefact_hashes", {})
        summary = arguments.get("summary", "")
        if not isinstance(run_id, str) or not run_id:
            raise ToolError("record_metrics: 'run_id' required")
        if not isinstance(metrics, dict) or not metrics:
            raise ToolError("record_metrics: 'metrics' must be a non-empty object")
        ws.notebook.close_run(
            run_id,
            metrics={k: float(v) for k, v in metrics.items()},
            artefact_hashes=dict(artefacts),
            summary=summary,
        )
        ws.graph.update_node(
            _run_node_id(run_id),
            data={
                "status": "closed",
                "metrics": {k: float(v) for k, v in metrics.items()},
            },
        )
        return f"run closed: {run_id} ({len(metrics)} metrics)"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary="record run metrics",
            target="lab_notebook",
        )


# --- analyse -------------------------------------------------------------


class AnalyseRunsTool(Tool):
    def __init__(self) -> None:
        super().__init__("analyse_runs", "Aggregate metrics across runs and propose follow-ups.")

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        run_ids = arguments.get("run_ids", [])
        analysis = arguments.get("analysis", "")
        if not isinstance(run_ids, list) or not run_ids:
            raise ToolError("analyse_runs: 'run_ids' must be a non-empty list")
        if not isinstance(analysis, str) or not analysis.strip():
            raise ToolError("analyse_runs: 'analysis' must be non-empty")
        # Build the analysis body with per-run metrics.
        rows = []
        for rid in run_ids:
            metrics = ws.notebook.metrics_for(rid)
            row = ", ".join(f"{k}={v:.4f}" for k, v in sorted(metrics.items()))
            rows.append(f"- `{rid}`: {row}")
        body = (
            f"# Analysis ({ws.experiment_id})\n\n"
            f"## Per-run metrics\n\n" + "\n".join(rows) + "\n\n"
            f"## Synthesis\n\n{analysis}\n"
        )
        page = ws.wiki.write(
            title=f"Analysis: {ws.experiment_id}",
            slug=f"analysis-{ws.experiment_id}",
            body=body,
            tags=["experiment", "analysis"],
            sources=[f"program_graph:{_run_node_id(r)}" for r in run_ids],
        )
        # Add Task nodes for each follow-up the analysis proposes.
        for follow in arguments.get("follow_ups", []) or []:
            tid = f"task:{follow.get('id', 'auto')}"
            if not ws.graph.has(tid):
                ws.graph.add_node(
                    tid,
                    NodeKind.TASK,
                    title=str(follow.get("title", "follow-up")),
                    data={
                        "summary": str(follow.get("summary", "")),
                        "status": "open",
                    },
                )
                if ws.experiment_id:
                    ws.graph.add_edge(
                        _exp_node_id(ws.experiment_id), tid, EdgeKind.MOTIVATES
                    )
        return f"analysis written: wiki:{page.slug}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary="write analysis page",
            target="analysis",
        )


# --- emit claim ----------------------------------------------------------


class EmitExperimentClaimTool(Tool):
    def __init__(self) -> None:
        super().__init__(
            "emit_experiment_claim",
            "Emit a claim with model_run evidence rows in the provenance ledger.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        claim_id = arguments.get("claim_id", "")
        text = arguments.get("text", "")
        run_ids = arguments.get("run_ids", [])
        if not isinstance(claim_id, str) or not claim_id:
            raise ToolError("emit_experiment_claim: 'claim_id' required")
        if not isinstance(text, str) or not text.strip():
            raise ToolError("emit_experiment_claim: 'text' must be non-empty")
        if not isinstance(run_ids, list) or not run_ids:
            raise ToolError("emit_experiment_claim: 'run_ids' must be non-empty")
        evidence = []
        for rid in run_ids:
            entry = ws.notebook.get(rid)
            evidence.append(
                Evidence(
                    kind="run",
                    locator=_run_node_id(rid),
                    hash=entry.record.recipe_hash,
                )
            )
        node_id = _claim_node_id(claim_id)
        if not ws.graph.has(node_id):
            ws.graph.add_node(
                node_id, NodeKind.CLAIM, title=text[:80], data={"text": text}
            )
        for rid in run_ids:
            ws.graph.add_edge(_run_node_id(rid), node_id, EdgeKind.SUPPORTS)
        ws.ledger.append(
            claim_id=claim_id,
            text=text,
            emitted_by=arguments.get("emitted_by", "experiment-lifecycle"),
            evidence=evidence,
            program_node_id=node_id,
        )
        return f"claim emitted: {claim_id} (runs={len(evidence)})"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary=f"emit experiment claim {arguments.get('claim_id', '')!r}",
            target=arguments.get("claim_id", ""),
        )
