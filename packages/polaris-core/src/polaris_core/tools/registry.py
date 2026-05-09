"""Tool registry — name lookup + manifest export for the model layer."""
from __future__ import annotations

from typing import Any

from .base import Tool, ToolCall, ToolError, ToolResult


class ToolNotFound(KeyError):
    """Raised when the loop dispatches a call to a name that isn't registered."""


class ToolRegistry:
    """In-memory registry: ``name -> Tool``.

    Phase 1a is in-memory only. Persistence and federation are not in
    scope for the core registry; the [skill engine](../../docs/blocks/09-skill-engine.md)
    in Phase 1d builds a layered registry on top.
    """

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"tool {tool.name!r} already registered")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise ToolNotFound(name) from exc

    def __contains__(self, name: str) -> bool:
        return name in self._tools

    def __len__(self) -> int:
        return len(self._tools)

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tools))

    def manifest(self) -> tuple[dict[str, Any], ...]:
        """Provider-agnostic manifest the model layer can hand to the LLM."""
        return tuple(
            {"name": t.name, "description": t.description}
            for t in self._tools.values()
        )

    def dispatch(self, call: ToolCall) -> ToolResult:
        """Run a tool call, capturing tool errors as structured failures."""
        try:
            tool = self.get(call.name)
        except ToolNotFound:
            return ToolResult(
                call_id=call.id,
                name=call.name,
                content=f"unknown tool: {call.name!r}",
                is_error=True,
            )
        try:
            content = tool.run(call.arguments)
        except ToolError as exc:
            return ToolResult(
                call_id=call.id,
                name=call.name,
                content=str(exc),
                is_error=True,
            )
        except Exception as exc:  # pragma: no cover — defensive
            return ToolResult(
                call_id=call.id,
                name=call.name,
                content=f"unexpected tool failure: {exc!r}",
                is_error=True,
            )
        return ToolResult(call_id=call.id, name=call.name, content=content)


__all__ = ["ToolNotFound", "ToolRegistry"]
