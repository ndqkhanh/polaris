"""BrowseComp-Plus harness tests (v2.3 P36)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from polaris_evals.benchmarks.browsecomp_plus import (
    BCPHarness,
    BCPTask,
    CitationGrader,
    DEFAULT_BCP_FIXTURE,
    load_bcp_tasks,
    run_browsecomp_plus,
)
from polaris_evals.benchmarks.browsecomp_plus.runner import BCPWorkflowOutput


def test_citation_grader_perfect_match_gives_overall_one() -> None:
    grader = CitationGrader()
    grade = grader.grade(
        emitted_doc_ids=("doc:a", "doc:b"),
        gold_doc_ids=("doc:a", "doc:b"),
        emitted_answer="The answer",
        expected_answer="the answer",
    )
    assert grade.precision == 1.0
    assert grade.recall == 1.0
    assert grade.f1 == 1.0
    assert grade.answer_match
    assert grade.overall == 1.0


def test_citation_grader_partial_recall() -> None:
    grader = CitationGrader()
    grade = grader.grade(
        emitted_doc_ids=("doc:a",),
        gold_doc_ids=("doc:a", "doc:b"),
        emitted_answer="x",
        expected_answer="x",
    )
    assert grade.precision == 1.0
    assert grade.recall == 0.5
    assert grade.f1 == pytest.approx(2 * 1.0 * 0.5 / 1.5)


def test_citation_grader_wrong_answer_drags_overall() -> None:
    grader = CitationGrader()
    grade = grader.grade(
        emitted_doc_ids=("doc:a", "doc:b"),
        gold_doc_ids=("doc:a", "doc:b"),
        emitted_answer="wrong",
        expected_answer="correct",
    )
    assert grade.f1 == 1.0
    assert not grade.answer_match
    assert grade.overall == 0.5


def test_load_bcp_tasks_round_trip(tmp_path: Path) -> None:
    spec = tmp_path / "bcp.jsonl"
    rows = [t.to_json() for t in DEFAULT_BCP_FIXTURE]
    spec.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    loaded = load_bcp_tasks(spec)
    assert len(loaded) == len(DEFAULT_BCP_FIXTURE)


def test_run_browsecomp_plus_scores_each_task() -> None:
    def workflow(task: BCPTask) -> BCPWorkflowOutput:
        return BCPWorkflowOutput(
            answer=task.expected_answer,
            emitted_doc_ids=task.gold_doc_ids,
        )

    scores = run_browsecomp_plus(DEFAULT_BCP_FIXTURE, workflow)
    assert all(s.grade.overall == 1.0 for s in scores)


def test_run_browsecomp_plus_eval_leak_guard() -> None:
    def bad(_t: BCPTask) -> BCPWorkflowOutput:
        return BCPWorkflowOutput(
            answer="x", emitted_doc_ids=(), purpose="research",
        )

    with pytest.raises(ValueError, match="BL-EVAL-LEAK"):
        run_browsecomp_plus(DEFAULT_BCP_FIXTURE[:1], bad)


def test_harness_persists_summary_with_match_rate(tmp_path: Path) -> None:
    def workflow(task: BCPTask) -> BCPWorkflowOutput:
        return BCPWorkflowOutput(
            answer=task.expected_answer,
            emitted_doc_ids=task.gold_doc_ids,
        )

    harness = BCPHarness(output_root=tmp_path)
    summary = harness.run(DEFAULT_BCP_FIXTURE, workflow, run_id="bcp-test")
    summary_doc = json.loads((tmp_path / "bcp-test" / "run_summary.json").read_text())
    assert summary_doc["answer_match_rate"] == 1.0
    assert summary_doc["mean_f1"] == 1.0
