"""Phase 2: experiment-lifecycle workflow E2E test."""
from __future__ import annotations

from pathlib import Path

from polaris_core.models import (
    CrossModelPair,
    MockExecutor,
    MockReviewer,
    ScriptedResponse,
    ToolCallRequest,
)
from polaris_skills.workflows.experiment import run


def _executor_script() -> list[ScriptedResponse]:
    return [
        # Design
        ScriptedResponse(
            text="designing",
            tool_calls=(
                ToolCallRequest(
                    id="t-1",
                    name="design_experiment",
                    arguments={
                        "experiment_id": "exp-001",
                        "hypothesis": "Layer-norm beats batch-norm on CIFAR-10 ResNet-18.",
                        "baselines": [
                            {"name": "batch-norm", "train_budget_steps": 10_000},
                            {"name": "layer-norm", "train_budget_steps": 10_000},
                        ],
                        "metric": "top1_accuracy",
                    },
                ),
            ),
        ),
        # Open run 1
        ScriptedResponse(
            text="opening run-1",
            tool_calls=(
                ToolCallRequest(
                    id="t-2",
                    name="open_run",
                    arguments={
                        "run_id": "run-1",
                        "recipe": {"variant": "batch-norm", "lr": 0.1, "epochs": 50},
                        "code_commit": "abc123",
                    },
                ),
            ),
        ),
        # Record run 1 metrics
        ScriptedResponse(
            text="recording run-1",
            tool_calls=(
                ToolCallRequest(
                    id="t-3",
                    name="record_metrics",
                    arguments={
                        "run_id": "run-1",
                        "metrics": {"top1_accuracy": 0.92},
                        "artefact_hashes": {"weights": "sha256:bn1"},
                        "summary": "BatchNorm baseline trained.",
                    },
                ),
            ),
        ),
        # Open run 2
        ScriptedResponse(
            text="opening run-2",
            tool_calls=(
                ToolCallRequest(
                    id="t-4",
                    name="open_run",
                    arguments={
                        "run_id": "run-2",
                        "recipe": {"variant": "layer-norm", "lr": 0.1, "epochs": 50},
                        "code_commit": "abc123",
                    },
                ),
            ),
        ),
        # Record run 2 metrics
        ScriptedResponse(
            text="recording run-2",
            tool_calls=(
                ToolCallRequest(
                    id="t-5",
                    name="record_metrics",
                    arguments={
                        "run_id": "run-2",
                        "metrics": {"top1_accuracy": 0.94},
                        "artefact_hashes": {"weights": "sha256:ln1"},
                        "summary": "LayerNorm variant trained.",
                    },
                ),
            ),
        ),
        # Analyse runs
        ScriptedResponse(
            text="analysing",
            tool_calls=(
                ToolCallRequest(
                    id="t-6",
                    name="analyse_runs",
                    arguments={
                        "run_ids": ["run-1", "run-2"],
                        "analysis": (
                            "LayerNorm yielded +2% top1 accuracy over BatchNorm "
                            "on CIFAR-10 ResNet-18 at equal train budget."
                        ),
                        "follow_ups": [
                            {
                                "id": "ext-cifar100",
                                "title": "Repeat on CIFAR-100",
                                "summary": "Verify on a harder dataset.",
                            },
                        ],
                    },
                ),
            ),
        ),
        # Emit claim
        ScriptedResponse(
            text="emitting claim",
            tool_calls=(
                ToolCallRequest(
                    id="t-7",
                    name="emit_experiment_claim",
                    arguments={
                        "claim_id": "ln-vs-bn-cifar10-1",
                        "text": (
                            "LayerNorm improves top1 accuracy by 2 percentage "
                            "points over BatchNorm on ResNet-18 / CIFAR-10 at "
                            "equal training budget."
                        ),
                        "run_ids": ["run-1", "run-2"],
                        "emitted_by": "executor-mock",
                    },
                ),
            ),
        ),
        # Finish
        ScriptedResponse(text="experiment cycle complete"),
    ]


def _reviewer_script() -> list[ScriptedResponse]:
    return [ScriptedResponse(text="verdict: supported")]


def test_experiment_workflow_end_to_end(tmp_path: Path) -> None:
    pair = CrossModelPair(
        executor=MockExecutor(script=_executor_script()),
        reviewer=MockReviewer(script=_reviewer_script()),
    )
    result = run(
        hypothesis="LayerNorm beats BatchNorm on CIFAR-10",
        program_dir=tmp_path,
        models=pair,
    )

    assert result.outcome.iterations == 8
    assert result.outcome.tool_calls_made == 7
    assert result.outcome.review_verdict == "verdict: supported"
    assert result.run_ids == ["run-1", "run-2"]
    assert result.claim_ids == ["ln-vs-bn-cifar10-1"]

    # Lab notebook closed both runs with metrics.
    assert result.workspace.notebook.metrics_for("run-1")["top1_accuracy"] > 0.9
    assert result.workspace.notebook.metrics_for("run-2")["top1_accuracy"] > 0.9

    # Graph: program + experiment + 2 runs + 1 claim + 1 task.
    by_kind: dict[str, int] = {}
    for n in result.workspace.graph.all_nodes():
        by_kind[n.kind.value] = by_kind.get(n.kind.value, 0) + 1
    assert by_kind["program"] == 1
    assert by_kind["experiment"] == 1
    assert by_kind["result"] == 2
    assert by_kind["claim"] == 1
    assert by_kind["task"] == 1   # follow-up

    # Wiki: design + analysis pages.
    assert any(s.startswith("design-") for s in result.wiki_slugs)
    assert any(s.startswith("analysis-") for s in result.wiki_slugs)

    # Provenance: claim with run evidence.
    claim = result.workspace.ledger.get("ln-vs-bn-cifar10-1")
    assert {e.kind for e in claim.evidence} == {"run"}
    assert {e.locator for e in claim.evidence} == {"result:run-1", "result:run-2"}
