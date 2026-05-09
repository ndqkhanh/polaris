"""Phase 2: sponsor report + handoff package tests."""
from __future__ import annotations

import json
from pathlib import Path

from polaris_core.memory import (
    EdgeKind,
    Evidence,
    NodeKind,
    ProgramGraph,
    ProvenanceLedger,
    ResearchWiki,
)
from polaris_core.observability import CostEntry, CostLedger
from polaris_ops import LabNotebook, package_handoff, sponsor_report


def _seed(tmp_path: Path) -> None:
    g = ProgramGraph(tmp_path)
    g.add_node("program", NodeKind.PROGRAM, title="P")
    g.add_node("task-1", NodeKind.TASK, title="open task A", data={"status": "open"})
    g.add_node(
        "task-2",
        NodeKind.TASK,
        title="closed task",
        data={"status": "closed"},
    )
    g.add_edge("program", "task-1", EdgeKind.MOTIVATES)
    w = ResearchWiki(tmp_path)
    w.write(title="A Page", body="hi")
    led = ProvenanceLedger(tmp_path)
    led.append(
        claim_id="c-1",
        text="A solid claim for the report.",
        emitted_by="m",
        evidence=[Evidence(kind="paper", locator="p:1")],
        verdict={"reviewer_model_id": "r", "verdict": "supported"},
    )
    nb = LabNotebook(tmp_path)
    nb.open_run("r-1", recipe={"x": 1})
    nb.close_run("r-1", metrics={"acc": 0.9})
    cl = CostLedger(tmp_path / ".polaris" / "events")
    cl.append(CostEntry(ts=1.0, model_id="m", family="x", tier="fast", tokens_in=1, tokens_out=1, cost_usd=0.01))


def test_sponsor_report_includes_section_headings(tmp_path: Path) -> None:
    _seed(tmp_path)
    rep = sponsor_report(tmp_path, since_ts=0.0)
    assert "# Sponsor report" in rep.body
    assert "## Highlights" in rep.body
    assert "## Claims" in rep.body
    assert "## Runs" in rep.body
    assert "## Open tasks" in rep.body


def test_sponsor_report_counts_artefacts(tmp_path: Path) -> None:
    _seed(tmp_path)
    rep = sponsor_report(tmp_path, since_ts=0.0)
    assert rep.claims_emitted == 1
    assert rep.runs_completed == 1
    assert "task-1" in rep.body


def test_sponsor_report_excludes_closed_tasks(tmp_path: Path) -> None:
    _seed(tmp_path)
    rep = sponsor_report(tmp_path, since_ts=0.0)
    assert "task-2" not in rep.body


def test_sponsor_report_window_filters_by_since_ts(tmp_path: Path) -> None:
    _seed(tmp_path)
    # Far-future window should produce a report with no new claims.
    rep = sponsor_report(tmp_path, since_ts=2 ** 31)
    assert rep.claims_emitted == 0
    assert "no new claims" in rep.body


def test_handoff_package_lists_open_tasks(tmp_path: Path) -> None:
    _seed(tmp_path)
    pkg = package_handoff(tmp_path, summary="hi")
    assert pkg.summary == "hi"
    assert "task-1" in pkg.open_task_ids
    assert "task-2" not in pkg.open_task_ids
    payload = json.loads(pkg.to_json())
    assert payload["program_dir"].endswith(str(tmp_path.name))
    assert "open_task_ids" in payload
