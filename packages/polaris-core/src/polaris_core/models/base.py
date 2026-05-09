"""Model provider abstraction + the family-tag taxonomy.

Every concrete provider (Anthropic, OpenAI, DeepSeek, Mock, ...) must
expose a stable ``family`` so the cross-model pair invariant
(ADR-002, block 02) can be enforced in code instead of in prose.

Family tags are bundled with the runtime; users cannot override the
mapping. See ``polaris_core.models.pair`` for the invariant check itself.
"""
from __future__ import annotations

import enum
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any


class FamilyTag(str, enum.Enum):
    """Stable family identifiers used by the cross-model pair invariant.

    Two providers share a family when they share a training prior — typically
    the same trainer org (Anthropic, OpenAI) or the same open-source base
    (Llama, Qwen). When in doubt, give the provider its own tag; we'd
    rather false-positive on cross-family than false-negative on
    self-review.
    """

    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GOOGLE = "google"
    DEEPSEEK = "deepseek"
    MISTRAL = "mistral"
    META_LLAMA = "meta_llama"
    QWEN = "qwen"
    KIMI = "kimi"
    MINIMAX = "minimax"
    GLM = "glm"
    COHERE = "cohere"
    MOCK_EXEC = "mock_exec"   # test doubles get distinct families so
    MOCK_REVIEW = "mock_review"  # the invariant is exercised in tests


@dataclass(frozen=True)
class Usage:
    """Token + cost accounting for one model call."""

    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0


@dataclass(frozen=True)
class ToolCallRequest:
    """Provider-agnostic shape for a tool the model wants the runtime to run."""

    id: str
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ModelResponse:
    """One response from a model call.

    ``text`` is the model's free-form output (may be empty if the model
    only emitted tool calls). ``tool_calls`` is the structured list of
    requested tool invocations. ``model_id`` and ``family`` are duplicated
    here so downstream consumers (HIR, cost ledger) don't have to round-trip
    to the provider object.
    """

    text: str
    tool_calls: tuple[ToolCallRequest, ...] = ()
    usage: Usage = field(default_factory=Usage)
    model_id: str = ""
    family: FamilyTag = FamilyTag.MOCK_EXEC
    finish_reason: str = "stop"


class Model(ABC):
    """Provider-agnostic LLM interface.

    Implementations MUST set ``model_id`` and ``family`` so the
    cross-model invariant can be enforced. Providers that don't fit the
    taxonomy should pick the most specific tag they can — we'd rather
    false-positive than silently allow same-family review.
    """

    model_id: str
    family: FamilyTag

    def __init__(self, model_id: str, family: FamilyTag) -> None:
        self.model_id = model_id
        self.family = family

    @abstractmethod
    def generate(
        self,
        messages: Sequence[dict[str, Any]],
        tools: Sequence[dict[str, Any]] | None = None,
    ) -> ModelResponse:
        """Synchronous generate. Async wrappers can wrap this in a thread."""


__all__ = ["FamilyTag", "Model", "ModelResponse", "ToolCallRequest", "Usage"]
