"""Phase 1a: model abstraction + cross-model invariant tests."""
from __future__ import annotations

import pytest

from polaris_core.models import (
    CrossModelInvariantError,
    CrossModelPair,
    FamilyTag,
    MockExecutor,
    MockReviewer,
    ScriptedResponse,
    ToolCallRequest,
    Usage,
)
from polaris_core.models.base import Model, ModelResponse


def test_mock_executor_default_response_is_ok() -> None:
    exec_ = MockExecutor()
    resp = exec_.generate([{"role": "user", "content": "hi"}])
    assert resp.text == "ok"
    assert resp.tool_calls == ()
    assert resp.family is FamilyTag.MOCK_EXEC
    assert exec_.call_count == 1


def test_mock_executor_returns_scripted_responses_in_order() -> None:
    exec_ = MockExecutor(
        script=[
            ScriptedResponse(text="first"),
            ScriptedResponse(text="second"),
            ScriptedResponse(text="third"),
        ]
    )
    out = [exec_.generate([])  for _ in range(4)]
    assert [r.text for r in out] == ["first", "second", "third", "first"]


def test_mock_executor_records_calls() -> None:
    exec_ = MockExecutor()
    exec_.generate([{"role": "user", "content": "hello"}], tools=[{"name": "echo"}])
    assert len(exec_.calls) == 1
    msgs, tools = exec_.calls[0]
    assert msgs[0]["content"] == "hello"
    assert tools is not None
    assert tools[0]["name"] == "echo"


def test_scripted_tool_call_request_is_carried_through() -> None:
    req = ToolCallRequest(id="call-1", name="echo", arguments={"text": "hi"})
    exec_ = MockExecutor(script=[ScriptedResponse(text="", tool_calls=(req,))])
    resp = exec_.generate([])
    assert resp.tool_calls == (req,)


def test_pair_with_no_reviewer_is_legal() -> None:
    pair = CrossModelPair(executor=MockExecutor())
    assert not pair.has_reviewer()


def test_pair_with_cross_family_reviewer_is_legal() -> None:
    pair = CrossModelPair(executor=MockExecutor(), reviewer=MockReviewer())
    assert pair.has_reviewer()


def test_pair_with_same_family_reviewer_raises() -> None:
    exec_ = MockExecutor()
    bad_reviewer = MockExecutor(model_id="mock-exec-v2")  # same family on purpose
    with pytest.raises(CrossModelInvariantError) as exc:
        CrossModelPair(executor=exec_, reviewer=bad_reviewer)
    msg = str(exc.value)
    assert "cross-model pair invariant violated" in msg.lower()
    assert "mock_exec" in msg


def test_allow_self_review_bypasses_invariant() -> None:
    exec_ = MockExecutor()
    bad_reviewer = MockExecutor(model_id="mock-exec-v2")
    pair = CrossModelPair(
        executor=exec_, reviewer=bad_reviewer, allow_self_review=True
    )
    assert pair.has_reviewer()


def test_model_abc_requires_generate() -> None:
    class _IncompleteModel(Model):
        pass

    with pytest.raises(TypeError):
        _IncompleteModel("x", FamilyTag.MOCK_EXEC)  # type: ignore[abstract]


def test_model_response_carries_family_for_downstream_consumers() -> None:
    resp = ModelResponse(
        text="hi",
        usage=Usage(tokens_in=3, tokens_out=2, cost_usd=0.001),
        model_id="claude-3-5",
        family=FamilyTag.ANTHROPIC,
    )
    assert resp.family is FamilyTag.ANTHROPIC
    assert resp.model_id == "claude-3-5"
    assert resp.usage.tokens_in == 3
