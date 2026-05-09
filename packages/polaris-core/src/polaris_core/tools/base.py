"""Tool ABC + ToolCall / ToolResult value types.

Tools are the only way the agent loop can affect the world. Every tool
has a stable ``name``, a human-readable ``description``, and a typed
``run`` method that takes a dict of arguments and returns a
``ToolResult``.

Permission Bridge (block 07) interposes between the loop's decision to
dispatch and the tool's ``run``; ClaimGate (block 08) interposes after.

Side-effecting tools opt into the bridge by overriding ``classify`` to
return a ``ResearchAction``. Read-only tools leave the default (returns
``None``) and are dispatched without consulting the bridge.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover — import-only
    from ..permissions import ResearchAction


class ToolError(RuntimeError):
    """Raised by a tool when an invocation fails for a tool-defined reason."""


@dataclass(frozen=True)
class ToolCall:
    """Resolved invocation of a tool, ready for dispatch."""

    id: str
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ToolResult:
    """Outcome of one tool dispatch.

    Successful results carry ``content``; failures set ``is_error=True``
    and put the message in ``content``. We deliberately do not raise out
    of tool dispatch — the loop needs structured failure information so it
    can decide whether to retry, escalate, or rephrase.
    """

    call_id: str
    name: str
    content: str
    is_error: bool = False


class Tool(ABC):
    """ABC every concrete tool implements."""

    name: str
    description: str

    def __init__(self, name: str, description: str) -> None:
        self.name = name
        self.description = description

    @abstractmethod
    def run(self, arguments: dict[str, Any]) -> str:
        """Execute the tool. Return the user-visible content string.

        Implementations should raise ``ToolError`` for tool-defined
        failures; the dispatcher converts those into a
        ``ToolResult(is_error=True, content=str(exc))``.
        """

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        """Classify a side-effecting call for the Permission Bridge.

        Default: ``None`` (read-only / pure compute, bridge is skipped).
        Side-effecting tools override and return a populated
        ``ResearchAction``.
        """
        del arguments
        return None


class EchoTool(Tool):
    """Trivial ``echo`` tool used by the agent-loop tests.

    Argument schema: ``{"text": str}``. Returns the text unchanged. This
    keeps the loop test harness self-contained — no MCP server, no real
    side effects, no flakes.
    """

    def __init__(self) -> None:
        super().__init__(
            name="echo",
            description="Echo the supplied text back. Used by tests; no real side effects.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        text = arguments.get("text", "")
        if not isinstance(text, str):
            raise ToolError("echo: 'text' argument must be a string")
        return text


__all__ = ["EchoTool", "Tool", "ToolCall", "ToolError", "ToolResult"]
