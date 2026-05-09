"""Reference model factories — message-translation tests via fake clients.

Live-API tests are gated on env vars (``ANTHROPIC_API_KEY`` /
``OPENAI_API_KEY``); they're not run by default to keep CI cost-free.
"""
from __future__ import annotations

import os
from types import SimpleNamespace

import pytest

from polaris_core.models import CrossModelPair, FamilyTag

from polaris_skills.model_factories import (
    AnthropicModel,
    OpenAIModel,
    pair_from_env,
    _anthropic_to_response,
    _openai_to_response,
    _split_anthropic_system,
)


# ---------------------------------------------------------------------------
# Module-level smoke
# ---------------------------------------------------------------------------


def test_module_imports_without_provider_sdks():
    """Pure import path — no anthropic / openai required."""
    from polaris_skills import model_factories

    assert hasattr(model_factories, "AnthropicModel")
    assert hasattr(model_factories, "OpenAIModel")
    assert hasattr(model_factories, "pair_from_env")


def test_pair_from_env_default_is_cross_family():
    pair = pair_from_env()
    assert pair.has_reviewer()
    # Cross-family pair satisfies ADR-002 without allow_self_review.


def test_pair_from_env_executor_only():
    pair = pair_from_env(reviewer_provider=None)
    assert not pair.has_reviewer()


def test_pair_from_env_rejects_unknown_provider():
    with pytest.raises(ValueError, match="unknown executor provider"):
        pair_from_env(executor_provider="bogus")
    with pytest.raises(ValueError, match="unknown reviewer provider"):
        pair_from_env(reviewer_provider="bogus")


# ---------------------------------------------------------------------------
# Anthropic — message translation
# ---------------------------------------------------------------------------


def test_anthropic_split_system_extracts_system_messages():
    msgs = [
        {"role": "system", "content": "You are helpful."},
        {"role": "user", "content": "Hello."},
        {"role": "system", "content": "Be concise."},
        {"role": "assistant", "content": "Hi!"},
    ]
    system, rest = _split_anthropic_system(msgs)
    assert "You are helpful." in system
    assert "Be concise." in system
    assert all(m.get("role") != "system" for m in rest)
    assert len(rest) == 2


def test_anthropic_response_translation_text_only():
    fake = SimpleNamespace(
        content=[SimpleNamespace(type="text", text="hello world")],
        usage=SimpleNamespace(input_tokens=10, output_tokens=4),
        stop_reason="end_turn",
    )
    out = _anthropic_to_response(fake, model_id="claude-test")
    assert out.text == "hello world"
    assert out.tool_calls == ()
    assert out.usage.tokens_in == 10
    assert out.usage.tokens_out == 4
    assert out.family == FamilyTag.ANTHROPIC
    assert out.finish_reason == "end_turn"


def test_anthropic_response_translation_with_tool_use():
    fake = SimpleNamespace(
        content=[
            SimpleNamespace(type="text", text="calling search"),
            SimpleNamespace(
                type="tool_use",
                id="tu-1",
                name="search",
                input={"query": "x"},
            ),
        ],
        usage=SimpleNamespace(input_tokens=5, output_tokens=2),
        stop_reason="tool_use",
    )
    out = _anthropic_to_response(fake, model_id="claude-test")
    assert out.text == "calling search"
    assert len(out.tool_calls) == 1
    assert out.tool_calls[0].name == "search"
    assert out.tool_calls[0].arguments == {"query": "x"}


def test_anthropic_model_calls_client_with_split_system():
    """The client receives system separately from messages, per Anthropic API."""

    class _FakeClient:
        def __init__(self):
            self.messages = self
            self.last_kwargs = None

        def create(self, **kwargs):
            self.last_kwargs = kwargs
            return SimpleNamespace(
                content=[SimpleNamespace(type="text", text="ok")],
                usage=SimpleNamespace(input_tokens=1, output_tokens=1),
                stop_reason="end_turn",
            )

    client = _FakeClient()
    m = AnthropicModel(model="claude-test", client=client)
    out = m.generate(
        messages=[
            {"role": "system", "content": "Be brief."},
            {"role": "user", "content": "Hi"},
        ],
        tools=None,
    )
    assert client.last_kwargs["system"] == "Be brief."
    assert client.last_kwargs["messages"] == [{"role": "user", "content": "Hi"}]
    assert out.text == "ok"


# ---------------------------------------------------------------------------
# OpenAI — message translation
# ---------------------------------------------------------------------------


def test_openai_response_translation_text_only():
    msg = SimpleNamespace(content="hi there", tool_calls=None)
    fake = SimpleNamespace(
        choices=[SimpleNamespace(message=msg, finish_reason="stop")],
        usage=SimpleNamespace(prompt_tokens=8, completion_tokens=3),
    )
    out = _openai_to_response(fake, model_id="gpt-test")
    assert out.text == "hi there"
    assert out.tool_calls == ()
    assert out.usage.tokens_in == 8
    assert out.usage.tokens_out == 3
    assert out.family == FamilyTag.OPENAI


def test_openai_response_translation_with_tool_calls():
    msg = SimpleNamespace(
        content=None,
        tool_calls=[
            SimpleNamespace(
                id="call-1",
                function=SimpleNamespace(
                    name="lookup",
                    arguments='{"q": "polaris"}',
                ),
            )
        ],
    )
    fake = SimpleNamespace(
        choices=[SimpleNamespace(message=msg, finish_reason="tool_calls")],
        usage=SimpleNamespace(prompt_tokens=6, completion_tokens=2),
    )
    out = _openai_to_response(fake, model_id="gpt-test")
    assert out.text == ""
    assert len(out.tool_calls) == 1
    assert out.tool_calls[0].name == "lookup"
    assert out.tool_calls[0].arguments == {"q": "polaris"}
    assert out.tool_calls[0].id == "call-1"


def test_openai_response_translation_handles_empty_choices():
    fake = SimpleNamespace(choices=[], usage=None)
    out = _openai_to_response(fake, model_id="gpt-test")
    assert out.text == ""
    assert out.tool_calls == ()


def test_openai_response_translation_handles_malformed_args():
    """Bad JSON in tool call arguments must not blow up."""
    msg = SimpleNamespace(
        content=None,
        tool_calls=[
            SimpleNamespace(
                id="x",
                function=SimpleNamespace(name="t", arguments="not-json"),
            )
        ],
    )
    fake = SimpleNamespace(
        choices=[SimpleNamespace(message=msg, finish_reason="tool_calls")],
        usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1),
    )
    out = _openai_to_response(fake, model_id="gpt-test")
    assert out.tool_calls[0].arguments == {}


def test_openai_model_calls_client_with_function_tools():
    """Verify the tool list is wrapped in the OpenAI {type: function} envelope."""
    captured = {}

    class _Completions:
        def create(self, **kwargs):
            captured.update(kwargs)
            msg = SimpleNamespace(content="ok", tool_calls=None)
            return SimpleNamespace(
                choices=[SimpleNamespace(message=msg, finish_reason="stop")],
                usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1),
            )

    class _ChatNS:
        def __init__(self):
            self.completions = _Completions()

    class _FakeClient:
        def __init__(self):
            self.chat = _ChatNS()

    client = _FakeClient()
    m = OpenAIModel(model="gpt-test", client=client)
    m.generate(
        messages=[{"role": "user", "content": "hi"}],
        tools=[{"name": "search", "description": "find stuff"}],
    )
    assert captured["model"] == "gpt-test"
    assert captured["tools"] == [
        {
            "type": "function",
            "function": {"name": "search", "description": "find stuff"},
        }
    ]


# ---------------------------------------------------------------------------
# Live-API smoke (gated on env vars; default-skipped)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not os.environ.get("ANTHROPIC_API_KEY"),
    reason="ANTHROPIC_API_KEY not set",
)
def test_anthropic_live_smoke():  # pragma: no cover — gated
    m = AnthropicModel(model="claude-haiku-4-5-20251001")
    out = m.generate(messages=[{"role": "user", "content": "Reply with: ok"}])
    assert out.text


@pytest.mark.skipif(
    not os.environ.get("OPENAI_API_KEY"),
    reason="OPENAI_API_KEY not set",
)
def test_openai_live_smoke():  # pragma: no cover — gated
    m = OpenAIModel(model="gpt-4.1-mini")
    out = m.generate(messages=[{"role": "user", "content": "Reply with: ok"}])
    assert out.text
