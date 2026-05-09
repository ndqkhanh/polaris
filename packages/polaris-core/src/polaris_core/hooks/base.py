"""Hook ABC + supporting types.

Hooks observe (and optionally veto) life-cycle events in the runtime.
The set of hook kinds is small and well-known; new kinds require the
ABC plus a hook bus dispatch site.
"""
from __future__ import annotations

import enum
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


class HookKind(str, enum.Enum):
    """Lifecycle points where hooks fire."""

    BEFORE_TOOL = "before_tool"           # right before ToolRegistry.dispatch
    AFTER_TOOL = "after_tool"             # right after, with ToolResult
    BEFORE_MODEL = "before_model"         # right before Model.generate
    AFTER_MODEL = "after_model"           # right after, with ModelResponse
    BEFORE_CLAIM = "before_claim"         # right before a claim is emitted
    AFTER_CLAIM = "after_claim"           # right after a claim is appended
    BEFORE_PUBLISH = "before_publish"     # right before any publish/push action
    AFTER_PROGRAM_TURN = "after_program_turn"  # daemon-mode end-of-turn


@dataclass
class HookContext:
    """Mutable context passed to hooks.

    The dispatcher fills the well-known fields; hooks may add custom
    keys to ``extras`` for downstream hooks. ``payload`` is the hook-kind
    specific object (e.g. ToolCall for before_tool, ToolResult for
    after_tool).
    """

    kind: HookKind
    payload: Any
    extras: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class HookResult:
    """Outcome of one hook invocation.

    ``ok=False`` aborts the surrounding action. ``message`` is logged in
    HIR and surfaced to the model on retry. Hooks SHOULD prefer ``ok=True``
    + side-effect logging unless the runtime invariant is broken.
    """

    ok: bool = True
    message: str = ""


class Hook(ABC):
    """Hooks are stateless observers of runtime events.

    A subclass advertises the kinds it cares about via ``kinds``; the
    registry routes events to it. ``run`` does the work and may abort
    the surrounding action by returning ``HookResult(ok=False, ...)``.
    """

    name: str
    kinds: tuple[HookKind, ...]

    def __init__(self, name: str, kinds: tuple[HookKind, ...]) -> None:
        if not kinds:
            raise ValueError("Hook must declare at least one HookKind")
        self.name = name
        self.kinds = kinds

    @abstractmethod
    def run(self, ctx: HookContext) -> HookResult:
        """Inspect / veto the event."""


__all__ = ["Hook", "HookContext", "HookKind", "HookResult"]
