"""AstaBench harness tests (v2.3 P36)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from polaris_evals.benchmarks.asta_bench import (
    AstaHarness,
    AstaSubBench,
    AstaTask,
    CostMeter,
    DEFAULT_ASTA_FIXTURE,
    load_asta_tasks,
    run_asta_bench,
)
from polaris_evals.benchmarks.deep_research_bench.runner import WorkflowOutput


def test_load_asta_tasks_filters_by_sub_bench(tmp_path: Path) -> None:
    spec = tmp_path / "asta.jsonl"
    rows = [t.to_json() for t in DEFAULT_ASTA_FIXTURE]
    spec.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    only_lit = load_asta_tasks(spec, sub_bench=AstaSubBench.LIT_UNDERSTANDING_SCHOLARQA)
    assert all(t.sub_bench is AstaSubBench.LIT_UNDERSTANDING_SCHOLARQA for t in only_lit)
    assert len(only_lit) == 1


def test_cost_meter_tracks_wall_and_usd() -> None:
    meter = CostMeter()
    meter.start()
    meter.add_task(usd=0.5)
    meter.add_task(usd=0.5)
    meter.stop()
    report = meter.report()
    assert report.task_count == 2
    assert report.usd_total == 1.0
    assert report.tasks_per_dollar == 2.0


def test_run_asta_bench_scores_all_tasks() -> None:
    def workflow(task: AstaTask) -> WorkflowOutput:
        return WorkflowOutput(
            report_text=" ".join(task.expected_keywords),
            claims=[], citation_tiers=["T1-PEER-REVIEWED"] * 3,
        )

    scores = run_asta_bench(DEFAULT_ASTA_FIXTURE, workflow)
    assert len(scores) == len(DEFAULT_ASTA_FIXTURE)
    assert all(s.score == 1.0 for s in scores)


def test_run_asta_bench_propagates_eval_leak() -> None:
    def bad(_t: AstaTask) -> WorkflowOutput:
        return WorkflowOutput(report_text="x", purpose="research")

    with pytest.raises(ValueError, match="BL-EVAL-LEAK"):
        run_asta_bench(DEFAULT_ASTA_FIXTURE[:1], bad)


def test_harness_persists_summary_with_cost_axis(tmp_path: Path) -> None:
    def workflow(task: AstaTask) -> WorkflowOutput:
        return WorkflowOutput(
            report_text=" ".join(task.expected_keywords),
            claims=[], citation_tiers=["T1-PEER-REVIEWED"],
        )

    harness = AstaHarness(output_root=tmp_path)
    summary = harness.run(
        DEFAULT_ASTA_FIXTURE, workflow,
        run_id="asta-test", cost_per_task_usd=0.10,
    )
    run_dir = tmp_path / "asta-test"
    assert (run_dir / "run_summary.json").exists()
    summary_doc = json.loads((run_dir / "run_summary.json").read_text())
    assert summary_doc["usd_total"] == pytest.approx(0.30)
    assert summary_doc["n_tasks"] == 3
