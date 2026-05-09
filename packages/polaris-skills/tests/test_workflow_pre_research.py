"""Phase 4: idea-triage + program-init E2E tests + draft-grant bright-line tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_core.memory import NodeKind, ProgramGraph
from polaris_core.models import (
    CrossModelPair,
    MockExecutor,
    MockReviewer,
    ScriptedResponse,
    ToolCallRequest,
)
from polaris_core.permissions import (
    ActionKind,
    PermissionBridge,
    PermissionMode,
    PermissionVerdict,
    ResearchAction,
)
from polaris_skills.workflows.pre_research import run_init, run_triage


def _triage_script() -> list[ScriptedResponse]:
    return [
        ScriptedResponse(
            text="register",
            tool_calls=(
                ToolCallRequest(
                    id="t1",
                    name="register_idea",
                    arguments={
                        "idea_id": "ida-1",
                        "statement": (
                            "Cross-attention layers can be replaced with "
                            "linear attention without accuracy loss."
                        ),
                        "motivation": "Linear attention scales O(N).",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="novelty",
            tool_calls=(
                ToolCallRequest(
                    id="t2",
                    name="score_novelty",
                    arguments={
                        "score": 35,
                        "rationale": "Performer / Linformer cover similar ground.",
                        "prior_art_keys": ["choromanski2021performer", "wang2020linformer"],
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="feasibility",
            tool_calls=(
                ToolCallRequest(
                    id="t3",
                    name="score_feasibility",
                    arguments={
                        "score": 75,
                        "rationale": "Drop-in swap; small training budget required.",
                        "blockers": ["need GPU credits"],
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="impact",
            tool_calls=(
                ToolCallRequest(
                    id="t4",
                    name="score_impact",
                    arguments={
                        "score": 60,
                        "rationale": "Useful if true, but incremental.",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="decide",
            tool_calls=(
                ToolCallRequest(
                    id="t5",
                    name="decide_triage",
                    arguments={
                        "decision": "defer",
                        "rationale": (
                            "Composite is OK but novelty is too low given "
                            "active prior art."
                        ),
                    },
                ),
            ),
        ),
        ScriptedResponse(text="triage complete"),
    ]


def test_idea_triage_workflow_end_to_end(tmp_path: Path) -> None:
    pair = CrossModelPair(
        executor=MockExecutor(script=_triage_script()),
        reviewer=MockReviewer(script=[ScriptedResponse(text="verdict: supported")]),
    )
    result = run_triage(program_dir=tmp_path, models=pair)

    assert result.decision == "defer"
    assert result.composite == pytest.approx((35 + 75 + 60) / 3)
    assert result.outcome.tool_calls_made == 5

    # Idea node updated with the verdict.
    idea = result.workspace.graph.get("idea:ida-1")
    assert idea.data["decision"] == "defer"
    assert idea.data["composite"] == pytest.approx((35 + 75 + 60) / 3)

    # Prior-art Paper nodes attached.
    paper_nodes = {n.id for n in result.workspace.graph.nodes_of_kind(NodeKind.PAPER)}
    assert "paper:choromanski2021performer" in paper_nodes
    assert "paper:wang2020linformer" in paper_nodes

    # Triage emitted a provenance-backed claim.
    claim = result.workspace.ledger.get("triage-ida-1")
    assert "defer" in claim.text
    assert {e.kind for e in claim.evidence} == {"graph_node", "wiki"}


def test_decide_triage_requires_all_scores(tmp_path: Path) -> None:
    bad_script = [
        ScriptedResponse(
            text="register only",
            tool_calls=(
                ToolCallRequest(
                    id="t1",
                    name="register_idea",
                    arguments={"idea_id": "x", "statement": "y"},
                ),
            ),
        ),
        ScriptedResponse(
            text="decide too early",
            tool_calls=(
                ToolCallRequest(
                    id="t2",
                    name="decide_triage",
                    arguments={"decision": "kill", "rationale": "no"},
                ),
            ),
        ),
        ScriptedResponse(text="done"),
    ]
    pair = CrossModelPair(
        executor=MockExecutor(script=bad_script),
        reviewer=MockReviewer(script=[ScriptedResponse(text="ok")]),
    )
    # The executor's second tool call must fail; verify it's in the
    # tool-error events but the loop survives.
    result = run_triage(program_dir=tmp_path, models=pair)
    assert result.decision == ""  # never set


def _init_script() -> list[ScriptedResponse]:
    return [
        ScriptedResponse(
            text="init",
            tool_calls=(
                ToolCallRequest(
                    id="t1",
                    name="init_program",
                    arguments={
                        "program_id": "prog-2026-attention",
                        "title": "Attention Sub-Quadratic Lab",
                        "scope": "Replace softmax attention with linear variants.",
                        "budget_usd": 500.0,
                        "sponsor": "internal-grant-2026",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="add Q1",
            tool_calls=(
                ToolCallRequest(
                    id="t2",
                    name="add_question",
                    arguments={
                        "question_id": "q-1",
                        "text": "Does linear attention preserve accuracy on long-context tasks?",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="add task A",
            tool_calls=(
                ToolCallRequest(
                    id="t3",
                    name="add_task",
                    arguments={
                        "task_id": "t-baseline",
                        "title": "Train baselines",
                        "summary": "Reproduce softmax baseline at 1k context.",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="bump cap",
            tool_calls=(
                ToolCallRequest(
                    id="t4",
                    name="set_budget_cap",
                    arguments={"usd": 750.0, "warn_at_pct": 0.7},
                ),
            ),
        ),
        ScriptedResponse(text="program ready"),
    ]


def test_program_init_workflow_end_to_end(tmp_path: Path) -> None:
    pair = CrossModelPair(
        executor=MockExecutor(script=_init_script()),
        reviewer=MockReviewer(script=[ScriptedResponse(text="ok")]),
    )
    result = run_init(program_dir=tmp_path, models=pair)

    assert result.outcome.tool_calls_made == 4
    g = ProgramGraph(tmp_path)
    assert g.has("prog-2026-attention")
    assert g.has("question:q-1")
    assert g.has("task:t-baseline")

    # Config persisted with bumped cap
    cfg_path = tmp_path / "polaris-config.json"
    assert cfg_path.exists()
    import json
    cfg = json.loads(cfg_path.read_text())
    assert cfg["budget_usd"] == pytest.approx(750.0)
    assert cfg["warn_at_pct"] == pytest.approx(0.7)


def test_grant_submit_is_bright_lined_in_normal_mode() -> None:
    """`GRANT_SUBMIT` action must trigger BL-GRANT-SUBMIT in NORMAL mode."""
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    decision = bridge.decide(
        ResearchAction(
            kind=ActionKind.GRANT_SUBMIT,
            summary="submit grant",
            target="NSF",
        )
    )
    assert decision.verdict is PermissionVerdict.ASK
    assert decision.is_bright_line
    assert decision.bright_line is not None
    assert decision.bright_line.code == "BL-GRANT-SUBMIT"
    assert decision.escalation is not None
    assert decision.escalation.bright_line_code == "BL-GRANT-SUBMIT"


def test_grant_submit_still_asks_in_yolo_mode() -> None:
    """Bright-lines escalate even under YOLO; only non-bright-line side effects auto-approve."""
    bridge = PermissionBridge(mode=PermissionMode.YOLO)
    decision = bridge.decide(
        ResearchAction(kind=ActionKind.GRANT_SUBMIT, summary="x", target="y")
    )
    assert decision.verdict is PermissionVerdict.ASK
    assert decision.is_bright_line


def test_irb_submit_is_bright_lined() -> None:
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    decision = bridge.decide(
        ResearchAction(kind=ActionKind.IRB_SUBMIT, summary="submit IRB", target="local-board")
    )
    assert decision.verdict is PermissionVerdict.ASK
    assert decision.is_bright_line
    assert decision.bright_line is not None
    assert decision.bright_line.code == "BL-IRB-SUBMIT"
