"""Phase 1a: agent-loop integration tests.

Exercise the loop end-to-end against the mock executor + reviewer pair,
the in-memory tool registry, and the JSONL HIR emitter. Asserts on:

- Tool-call dispatch happens.
- HIR events are emitted in the expected order.
- Cost ledger receives one entry per model call.
- Reviewer is called when configured.
- max_iterations is respected.
- require_reviewer + missing reviewer is rejected at construction.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from polaris_core.loop import AgentLoop, LoopConfig
from polaris_core.models import (
    CrossModelPair,
    MockExecutor,
    MockReviewer,
    ScriptedResponse,
    ToolCallRequest,
    Usage,
)
from polaris_core.observability import CostLedger, HIREmitter, HIREventKind
from polaris_core.tools import EchoTool, ToolRegistry


def _wire(tmp_path: Path, executor_script, reviewer_script=None):
    exec_ = MockExecutor(script=executor_script)
    reviewer = MockReviewer(script=reviewer_script) if reviewer_script else None
    pair = CrossModelPair(executor=exec_, reviewer=reviewer)
    reg = ToolRegistry()
    reg.register(EchoTool())
    em = HIREmitter(tmp_path)
    cost = CostLedger(tmp_path)
    return AgentLoop(pair, reg, em, cost), exec_, reviewer, em, cost


def test_loop_runs_one_turn_when_executor_emits_no_tool_calls(tmp_path: Path) -> None:
    loop, exec_, _, em, cost = _wire(
        tmp_path,
        executor_script=[
            ScriptedResponse(text="done", usage=Usage(tokens_in=5, tokens_out=2)),
        ],
    )
    out = loop.run([{"role": "user", "content": "hi"}])
    assert out.iterations == 1
    assert out.tool_calls_made == 0
    assert out.final_text == "done"
    assert out.halted_reason == "model_finished"
    assert out.review_verdict is None
    assert exec_.call_count == 1
    # HIR has start + step + model_call + model_result + end
    lines = em.path.read_text(encoding="utf-8").splitlines()
    kinds = [json.loads(line)["kind"] for line in lines]
    assert kinds[0] == HIREventKind.AGENT_LOOP_START.value
    assert kinds[-1] == HIREventKind.AGENT_LOOP_END.value
    assert HIREventKind.MODEL_CALL.value in kinds
    assert HIREventKind.MODEL_RESULT.value in kinds
    # Cost ledger gets one entry for the executor call
    assert len(cost.entries()) == 1
    assert cost.entries()[0].purpose == "executor"


def test_loop_dispatches_tool_call_then_finishes(tmp_path: Path) -> None:
    loop, exec_, _, em, _ = _wire(
        tmp_path,
        executor_script=[
            ScriptedResponse(
                text="",
                tool_calls=(ToolCallRequest(id="c-1", name="echo", arguments={"text": "world"}),),
            ),
            ScriptedResponse(text="ok done"),
        ],
    )
    out = loop.run([{"role": "user", "content": "echo world"}])
    assert out.tool_calls_made == 1
    assert out.iterations == 2
    assert out.final_text == "ok done"
    assert exec_.call_count == 2
    # The transcript carries the tool result message
    tool_msgs = [m for m in out.transcript if m.get("role") == "tool"]
    assert len(tool_msgs) == 1
    assert tool_msgs[0]["content"] == "world"
    # HIR carries one Tool.call + one Tool.result
    lines = em.path.read_text(encoding="utf-8").splitlines()
    kinds = [json.loads(line)["kind"] for line in lines]
    assert kinds.count(HIREventKind.TOOL_CALL.value) == 1
    assert kinds.count(HIREventKind.TOOL_RESULT.value) == 1


def test_loop_invokes_reviewer_when_pair_has_one(tmp_path: Path) -> None:
    loop, _, reviewer, _, cost = _wire(
        tmp_path,
        executor_script=[ScriptedResponse(text="exec-final")],
        reviewer_script=[ScriptedResponse(text="verdict: supported")],
    )
    out = loop.run([{"role": "user", "content": "go"}])
    assert reviewer is not None
    assert reviewer.call_count == 1
    assert out.review_verdict == "verdict: supported"
    # Two cost entries: one executor, one reviewer
    purposes = [e.purpose for e in cost.entries()]
    assert purposes.count("executor") == 1
    assert purposes.count("reviewer") == 1


def test_loop_respects_max_iterations(tmp_path: Path) -> None:
    # Executor never finishes — always emits a tool call
    spam_call = ToolCallRequest(id="c-x", name="echo", arguments={"text": "."})
    loop, exec_, _, _, _ = _wire(
        tmp_path,
        executor_script=[ScriptedResponse(text="", tool_calls=(spam_call,))],
    )
    loop.config = LoopConfig(max_iterations=3)
    out = loop.run([{"role": "user", "content": "go"}])
    assert out.iterations == 3
    assert out.halted_reason == "max_iterations_hit"
    assert exec_.call_count == 3


def test_loop_construction_rejects_require_reviewer_with_no_reviewer(tmp_path: Path) -> None:
    pair = CrossModelPair(executor=MockExecutor())
    reg = ToolRegistry()
    em = HIREmitter(tmp_path)
    cost = CostLedger(tmp_path)
    with pytest.raises(ValueError) as exc:
        AgentLoop(
            pair,
            reg,
            em,
            cost,
            config=LoopConfig(require_reviewer=True),
        )
    assert "require_reviewer" in str(exc.value)


def test_loop_records_review_verdict_in_end_event(tmp_path: Path) -> None:
    loop, _, _, em, _ = _wire(
        tmp_path,
        executor_script=[ScriptedResponse(text="done")],
        reviewer_script=[ScriptedResponse(text="verdict: partial")],
    )
    loop.run([{"role": "user", "content": "ok"}])
    lines = em.path.read_text(encoding="utf-8").splitlines()
    end_event = next(
        json.loads(line)
        for line in lines
        if json.loads(line)["kind"] == HIREventKind.AGENT_LOOP_END.value
    )
    assert end_event["payload"]["review_verdict"] == "verdict: partial"
