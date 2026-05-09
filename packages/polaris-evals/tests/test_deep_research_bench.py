"""Deep Research Bench harness tests (v2.2 P31)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from polaris_evals.benchmarks.deep_research_bench import (
    DEFAULT_FIXTURE_TASKS,
    DeepResearchHarness,
    FactScorer,
    RACEJudge,
    Task,
    TaskFieldCategory,
    assert_eval_isolation,
    load_tasks,
    run_deep_research_bench,
)
from polaris_evals.benchmarks.deep_research_bench.runner import WorkflowOutput


# --- Tasks -----------------------------------------------------------------


def test_default_fixture_covers_five_categories() -> None:
    cats = {t.field_category for t in DEFAULT_FIXTURE_TASKS}
    assert cats == {
        TaskFieldCategory.CS_ML,
        TaskFieldCategory.BIOMED,
        TaskFieldCategory.MATH,
        TaskFieldCategory.SOCIAL,
        TaskFieldCategory.ENGINEERING,
    }


def test_load_tasks_round_trip_jsonl(tmp_path: Path) -> None:
    spec = tmp_path / "tasks.jsonl"
    rows = [t.to_json() for t in DEFAULT_FIXTURE_TASKS[:2]]
    spec.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    loaded = load_tasks(spec)
    assert len(loaded) == 2
    assert loaded[0].task_id == DEFAULT_FIXTURE_TASKS[0].task_id


def test_load_tasks_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_tasks(tmp_path / "missing.jsonl")


# --- RACEJudge -------------------------------------------------------------


def test_race_weights_per_category_sum_to_one() -> None:
    judge = RACEJudge()
    for cat in TaskFieldCategory:
        task = Task(task_id="t", field_category=cat, prompt="x",
                    ground_truth_keywords=("foo",))
        score = judge.evaluate(task, "foo bar", citation_count=5)
        assert abs(sum(score.weights) - 1.0) < 1e-9


def test_race_keyword_coverage_lifts_score() -> None:
    judge = RACEJudge()
    task = DEFAULT_FIXTURE_TASKS[0]      # CS/ML — keywords: cross-family, adversarial, …
    keyword_dense = "# Survey\n cross-family adversarial review tournament elo are key"
    poor = "# blank\n nothing relevant here"
    high = judge.evaluate(task, keyword_dense, citation_count=5)
    low = judge.evaluate(task, poor, citation_count=5)
    assert high.overall > low.overall


def test_race_depth_scales_with_citation_count() -> None:
    judge = RACEJudge()
    task = DEFAULT_FIXTURE_TASKS[0]
    no_cites = judge.evaluate(task, "# x\n cross-family adversarial", citation_count=0)
    full_cites = judge.evaluate(task, "# x\n cross-family adversarial", citation_count=5)
    assert full_cites.depth > no_cites.depth


# --- FactScorer ------------------------------------------------------------


def test_fact_score_higher_with_t1_tiers() -> None:
    scorer = FactScorer()
    claims = [("Cross-family review prevents self-play blind spots",
               ["Cross-family review prevents self-play blind spots in research agents"])]
    t1 = scorer.evaluate(task_id="t", claims=claims,
                          citation_tiers=["T1-PEER-REVIEWED", "T1-PEER-REVIEWED"])
    t3 = scorer.evaluate(task_id="t", claims=claims,
                          citation_tiers=["T3-DISCUSSION", "T3-DISCUSSION"])
    assert t1.overall > t3.overall


def test_fact_score_zero_for_no_claims() -> None:
    scorer = FactScorer()
    out = scorer.evaluate(task_id="t", claims=[], citation_tiers=["T1-PEER-REVIEWED"])
    assert out.overall == 0.0


def test_fact_red_tier_drags_quality_down() -> None:
    scorer = FactScorer()
    claims = [("a claim", ["a claim about something"])]
    out = scorer.evaluate(task_id="t", claims=claims, citation_tiers=["RED-RETRACTED"])
    assert out.tier_quality == 0.0


# --- Runner / BL-EVAL-LEAK -------------------------------------------------


def test_assert_eval_isolation_refuses_research_purpose() -> None:
    bad = WorkflowOutput(report_text="x", purpose="research")
    with pytest.raises(ValueError, match="BL-EVAL-LEAK"):
        assert_eval_isolation(bad)


def test_assert_eval_isolation_admits_eval_purpose() -> None:
    ok = WorkflowOutput(report_text="x", purpose="eval")
    assert_eval_isolation(ok) is None


def test_runner_scores_each_task() -> None:
    def workflow(task: Task) -> WorkflowOutput:
        return WorkflowOutput(
            report_text=f"# {task.task_id}\n " + " ".join(task.ground_truth_keywords),
            claims=[(task.prompt, [task.prompt + " " + " ".join(task.ground_truth_keywords)])],
            citation_tiers=["T1-PEER-REVIEWED"] * task.expected_min_citations,
        )

    scores = run_deep_research_bench(DEFAULT_FIXTURE_TASKS, workflow)
    assert len(scores) == len(DEFAULT_FIXTURE_TASKS)
    assert all(s.race.overall > 0 for s in scores)
    assert all(s.fact.overall > 0 for s in scores)


def test_runner_propagates_eval_leak_failure() -> None:
    def bad_workflow(task: Task) -> WorkflowOutput:
        return WorkflowOutput(report_text="leaked", purpose="research")

    with pytest.raises(ValueError, match="BL-EVAL-LEAK"):
        run_deep_research_bench(DEFAULT_FIXTURE_TASKS[:1], bad_workflow)


# --- Harness end-to-end ----------------------------------------------------


def test_harness_persists_per_task_and_summary(tmp_path: Path) -> None:
    def workflow(task: Task) -> WorkflowOutput:
        return WorkflowOutput(
            report_text="# r\n " + " ".join(task.ground_truth_keywords),
            claims=[(task.prompt, [task.prompt])],
            citation_tiers=["T1-PEER-REVIEWED"] * 5,
        )

    harness = DeepResearchHarness(output_root=tmp_path)
    summary = harness.run(DEFAULT_FIXTURE_TASKS[:2], workflow, run_id="t-run")
    assert summary.n_tasks == 2
    assert summary.mean_race > 0
    assert summary.mean_fact > 0
    run_dir = tmp_path / "t-run"
    assert (run_dir / "run_summary.json").exists()
    per_task = list(run_dir.glob("*.json"))
    # 2 task files + 1 run_summary.json
    assert len(per_task) == 3
