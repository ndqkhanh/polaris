"""Reference model factories for :mod:`polaris_skills.workflow_registry`.

Production deployments compose their workflow registry from these
factories::

    from polaris_skills.model_factories import (
        AnthropicModel, OpenAIModel, pair_from_env,
    )
    from polaris_skills.workflow_registry import (
        make_lit_survey_handler, make_pre_research_handlers,
    )

    def my_models(_args: dict):
        return pair_from_env(
            executor_provider="anthropic",
            reviewer_provider="openai",
        )

    registry = {
        "lit_survey": make_lit_survey_handler(my_models),
        **make_pre_research_handlers(my_models),
    }

Design notes
------------
* SDK imports are **lazy** so this module imports cleanly without
  ``anthropic`` or ``openai`` installed; the import only fires when a
  caller actually constructs a model.
* The translation layer between Polaris's ``ModelResponse`` and each
  vendor's response type is intentionally minimal — text + tool_calls
  + usage + finish_reason. Production deployments that need richer
  state (cache hits, reasoning tokens, etc.) subclass and extend.
* The cross-model invariant (ADR-002) is preserved by tagging
  Anthropic with ``FamilyTag.ANTHROPIC`` and OpenAI with
  ``FamilyTag.OPENAI`` — pairing one as executor and the other as
  reviewer satisfies the invariant without ``allow_self_review``.
"""
from __future__ import annotations

import json
import os
from typing import Any, Sequence

from polaris_core.models import (
    CrossModelPair,
    FamilyTag,
    Model,
    ModelResponse,
    ToolCallRequest,
    Usage,
)


# ---------------------------------------------------------------------------
# Anthropic
# ---------------------------------------------------------------------------


class AnthropicModel(Model):
    """Wrap the official ``anthropic`` SDK as a Polaris :class:`Model`.

    Construction is cheap; the SDK client is built lazily on first
    ``generate`` call. Pass ``client=`` for tests / fakes.
    """

    def __init__(
        self,
        *,
        model: str = "claude-opus-4-7",
        client: Any | None = None,
        max_tokens: int = 4096,
    ) -> None:
        super().__init__(model_id=model, family=FamilyTag.ANTHROPIC)
        self._model = model
        self._client = client
        self._max_tokens = max_tokens

    def _ensure_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            import anthropic  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "AnthropicModel requires the 'anthropic' package; "
                "pip install anthropic"
            ) from exc
        self._client = anthropic.Anthropic()
        return self._client

    def generate(
        self,
        messages: Sequence[dict[str, Any]],
        tools: Sequence[dict[str, Any]] | None = None,
    ) -> ModelResponse:
        client = self._ensure_client()

        system, conversation = _split_anthropic_system(messages)
        kwargs: dict[str, Any] = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "messages": list(conversation),
        }
        if system:
            kwargs["system"] = system
        if tools:
            kwargs["tools"] = list(tools)

        resp = client.messages.create(**kwargs)
        return _anthropic_to_response(resp, model_id=self._model)


def _split_anthropic_system(
    messages: Sequence[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]]]:
    """Anthropic's API takes ``system`` separately from ``messages``."""
    system_parts = [
        m.get("content", "") for m in messages if m.get("role") == "system"
    ]
    rest = [m for m in messages if m.get("role") != "system"]
    return ("\n\n".join(s for s in system_parts if s), rest)


def _anthropic_to_response(resp: Any, *, model_id: str) -> ModelResponse:
    text_parts: list[str] = []
    tool_calls: list[ToolCallRequest] = []
    for block in getattr(resp, "content", []):
        block_type = getattr(block, "type", None) or (
            block.get("type") if isinstance(block, dict) else None
        )
        if block_type == "text":
            text_parts.append(
                getattr(block, "text", None) or block.get("text", "")
            )
        elif block_type == "tool_use":
            tool_calls.append(
                ToolCallRequest(
                    id=getattr(block, "id", None) or block.get("id", ""),
                    name=getattr(block, "name", None) or block.get("name", ""),
                    arguments=dict(
                        getattr(block, "input", None) or block.get("input", {})
                    ),
                )
            )
    usage_obj = getattr(resp, "usage", None)
    usage = Usage(
        tokens_in=getattr(usage_obj, "input_tokens", 0) or 0,
        tokens_out=getattr(usage_obj, "output_tokens", 0) or 0,
    )
    finish = getattr(resp, "stop_reason", "stop") or "stop"
    return ModelResponse(
        text="".join(text_parts),
        tool_calls=tuple(tool_calls),
        usage=usage,
        model_id=model_id,
        family=FamilyTag.ANTHROPIC,
        finish_reason=str(finish),
    )


# ---------------------------------------------------------------------------
# OpenAI
# ---------------------------------------------------------------------------


class OpenAIModel(Model):
    """Wrap the official ``openai`` SDK as a Polaris :class:`Model`."""

    def __init__(
        self,
        *,
        model: str = "gpt-4.1",
        client: Any | None = None,
    ) -> None:
        super().__init__(model_id=model, family=FamilyTag.OPENAI)
        self._model = model
        self._client = client

    def _ensure_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            from openai import OpenAI  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "OpenAIModel requires the 'openai' package; pip install openai"
            ) from exc
        self._client = OpenAI()
        return self._client

    def generate(
        self,
        messages: Sequence[dict[str, Any]],
        tools: Sequence[dict[str, Any]] | None = None,
    ) -> ModelResponse:
        client = self._ensure_client()
        kwargs: dict[str, Any] = {
            "model": self._model,
            "messages": list(messages),
        }
        if tools:
            kwargs["tools"] = [
                {"type": "function", "function": dict(t)} for t in tools
            ]
        resp = client.chat.completions.create(**kwargs)
        return _openai_to_response(resp, model_id=self._model)


def _openai_to_response(resp: Any, *, model_id: str) -> ModelResponse:
    choices = getattr(resp, "choices", []) or []
    if not choices:
        return ModelResponse(text="", model_id=model_id, family=FamilyTag.OPENAI)
    msg = choices[0].message
    text = getattr(msg, "content", "") or ""
    tool_calls: list[ToolCallRequest] = []
    for tc in getattr(msg, "tool_calls", []) or []:
        fn = getattr(tc, "function", None) or {}
        name = getattr(fn, "name", "") or fn.get("name", "")
        raw_args = getattr(fn, "arguments", "") or fn.get("arguments", "")
        try:
            args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
        except json.JSONDecodeError:
            args = {}
        tool_calls.append(
            ToolCallRequest(
                id=getattr(tc, "id", None) or "",
                name=name,
                arguments=args,
            )
        )
    usage_obj = getattr(resp, "usage", None)
    usage = Usage(
        tokens_in=getattr(usage_obj, "prompt_tokens", 0) or 0,
        tokens_out=getattr(usage_obj, "completion_tokens", 0) or 0,
    )
    finish = getattr(choices[0], "finish_reason", "stop") or "stop"
    return ModelResponse(
        text=str(text),
        tool_calls=tuple(tool_calls),
        usage=usage,
        model_id=model_id,
        family=FamilyTag.OPENAI,
        finish_reason=str(finish),
    )


# ---------------------------------------------------------------------------
# Convenience factory
# ---------------------------------------------------------------------------


_PROVIDERS = {
    "anthropic": (AnthropicModel, "claude-opus-4-7"),
    "openai": (OpenAIModel, "gpt-4.1"),
}


def pair_from_env(
    *,
    executor_provider: str = "anthropic",
    reviewer_provider: str | None = "openai",
    executor_model: str | None = None,
    reviewer_model: str | None = None,
    allow_self_review: bool = False,
) -> CrossModelPair:
    """Build a :class:`CrossModelPair` from provider names + env vars.

    Production deployments call this once per program and feed the result
    to the workflow registry's ``models_factory``. The cross-model
    invariant is satisfied by default (anthropic executor + openai
    reviewer); pass ``reviewer_provider=None`` for executor-only setups.
    """
    if executor_provider not in _PROVIDERS:
        raise ValueError(
            f"unknown executor provider {executor_provider!r}; "
            f"choose from {sorted(_PROVIDERS)}"
        )
    exec_cls, exec_default_model = _PROVIDERS[executor_provider]
    executor = exec_cls(model=executor_model or exec_default_model)

    reviewer: Model | None = None
    if reviewer_provider:
        if reviewer_provider not in _PROVIDERS:
            raise ValueError(
                f"unknown reviewer provider {reviewer_provider!r}"
            )
        rev_cls, rev_default_model = _PROVIDERS[reviewer_provider]
        reviewer = rev_cls(model=reviewer_model or rev_default_model)

    return CrossModelPair(
        executor=executor,
        reviewer=reviewer,
        allow_self_review=allow_self_review,
    )


__all__ = [
    "AnthropicModel",
    "OpenAIModel",
    "pair_from_env",
]
