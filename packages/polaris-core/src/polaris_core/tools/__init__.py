"""Polaris tool registry — typed tool calls dispatched from the agent loop.

Phase 1a ships the ABC, the registry, and a tiny ``EchoTool`` used in
tests. Real tools land alongside skills in Phase 1f and the domain
shells in Phase 2+.
"""
from __future__ import annotations

from .base import EchoTool, Tool, ToolCall, ToolError, ToolResult
from .registry import ToolNotFound, ToolRegistry

__all__ = [
    "EchoTool",
    "Tool",
    "ToolCall",
    "ToolError",
    "ToolNotFound",
    "ToolRegistry",
    "ToolResult",
]
