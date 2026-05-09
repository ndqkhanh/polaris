"""Mock model providers used by every test that touches the agent loop.

Two distinct families (``MOCK_EXEC`` and ``MOCK_REVIEW``) so the
cross-model pair invariant exercises in tests, not just in prod.

Tests parametrise behaviour via ``ScriptedResponse`` lists: each call to
``generate`` returns the next scripted response, looping back to the
first when the script is exhausted (so tests don't have to count exactly).
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

from .base import FamilyTag, Model, ModelResponse, ToolCallRequest, Usage


@dataclass
class ScriptedResponse:
    """One scripted reply for a mock model."""

    text: str = ""
    tool_calls: tuple[ToolCallRequest, ...] = ()
    usage: Usage = field(default_factory=Usage)
    finish_reason: str = "stop"


class _ScriptedModel(Model):
    """Internal base — exposes a knob for the script and a call counter."""

    def __init__(
        self,
        model_id: str,
        family: FamilyTag,
        script: Iterable[ScriptedResponse] | None = None,
    ) -> None:
        super().__init__(model_id, family)
        self._script: list[ScriptedResponse] = list(script or [ScriptedResponse(text="ok")])
        self._call_count: int = 0
        self.calls: list[tuple[Sequence[dict[str, Any]], Sequence[dict[str, Any]] | None]] = []

    def generate(
        self,
        messages: Sequence[dict[str, Any]],
        tools: Sequence[dict[str, Any]] | None = None,
    ) -> ModelResponse:
        self.calls.append((tuple(messages), tuple(tools) if tools else None))
        scripted = self._script[self._call_count % len(self._script)]
        self._call_count += 1
        return ModelResponse(
            text=scripted.text,
            tool_calls=scripted.tool_calls,
            usage=scripted.usage,
            model_id=self.model_id,
            family=self.family,
            finish_reason=scripted.finish_reason,
        )

    @property
    def call_count(self) -> int:
        return self._call_count


class MockExecutor(_ScriptedModel):
    """Default test double for the executor seat."""

    def __init__(
        self,
        script: Iterable[ScriptedResponse] | None = None,
        model_id: str = "mock-exec-v1",
    ) -> None:
        super().__init__(model_id=model_id, family=FamilyTag.MOCK_EXEC, script=script)


class MockReviewer(_ScriptedModel):
    """Default test double for the reviewer seat — distinct family from MockExecutor."""

    def __init__(
        self,
        script: Iterable[ScriptedResponse] | None = None,
        model_id: str = "mock-review-v1",
    ) -> None:
        super().__init__(model_id=model_id, family=FamilyTag.MOCK_REVIEW, script=script)


__all__ = ["MockExecutor", "MockReviewer", "ScriptedResponse"]
