"""Phase 1a: tool registry + dispatch tests."""
from __future__ import annotations

import pytest

from polaris_core.tools import (
    EchoTool,
    Tool,
    ToolCall,
    ToolError,
    ToolNotFound,
    ToolRegistry,
)


def test_registry_starts_empty() -> None:
    reg = ToolRegistry()
    assert len(reg) == 0
    assert reg.names() == ()
    assert reg.manifest() == ()


def test_registry_registers_and_looks_up_by_name() -> None:
    reg = ToolRegistry()
    echo = EchoTool()
    reg.register(echo)
    assert "echo" in reg
    assert reg.get("echo") is echo


def test_registry_refuses_duplicate_registration() -> None:
    reg = ToolRegistry()
    reg.register(EchoTool())
    with pytest.raises(ValueError):
        reg.register(EchoTool())


def test_registry_get_missing_raises_tool_not_found() -> None:
    reg = ToolRegistry()
    with pytest.raises(ToolNotFound):
        reg.get("missing")


def test_registry_manifest_exposes_name_and_description() -> None:
    reg = ToolRegistry()
    reg.register(EchoTool())
    manifest = reg.manifest()
    assert len(manifest) == 1
    assert manifest[0]["name"] == "echo"
    assert "echo" in manifest[0]["description"].lower()


def test_dispatch_runs_tool_and_returns_content() -> None:
    reg = ToolRegistry()
    reg.register(EchoTool())
    result = reg.dispatch(
        ToolCall(id="c-1", name="echo", arguments={"text": "hello"})
    )
    assert result.is_error is False
    assert result.content == "hello"
    assert result.call_id == "c-1"


def test_dispatch_unknown_tool_returns_structured_failure() -> None:
    reg = ToolRegistry()
    result = reg.dispatch(ToolCall(id="c-2", name="nope", arguments={}))
    assert result.is_error is True
    assert "unknown tool" in result.content.lower()


def test_dispatch_tool_error_returns_structured_failure() -> None:
    reg = ToolRegistry()
    reg.register(EchoTool())
    result = reg.dispatch(
        ToolCall(id="c-3", name="echo", arguments={"text": 12345})
    )
    assert result.is_error is True
    assert "string" in result.content.lower()


def test_dispatch_unexpected_failure_is_caught() -> None:
    class _Boom(Tool):
        def __init__(self) -> None:
            super().__init__("boom", "raises an unexpected error")

        def run(self, arguments: dict) -> str:
            raise RuntimeError("kaboom")

    reg = ToolRegistry()
    reg.register(_Boom())
    result = reg.dispatch(ToolCall(id="c-4", name="boom", arguments={}))
    assert result.is_error is True
    assert "unexpected" in result.content.lower()


def test_tool_error_subclasses_runtime_error() -> None:
    assert issubclass(ToolError, RuntimeError)
