"""Phase 1c: agent loop integration with Permission Bridge + Hook bus."""
from __future__ import annotations

import json
from pathlib import Path

from polaris_core.hooks import Hook, HookContext, HookKind, HookRegistry, HookResult
from polaris_core.loop import AgentLoop
from polaris_core.models import (
    CrossModelPair,
    MockExecutor,
    ScriptedResponse,
    ToolCallRequest,
)
from polaris_core.observability import CostLedger, HIREmitter, HIREventKind
from polaris_core.permissions import (
    ActionKind,
    PermissionBridge,
    PermissionMode,
    ResearchAction,
)
from polaris_core.tools import EchoTool, Tool, ToolRegistry


class _PublishTool(Tool):
    """Tool that always classifies as a bright-line publish action."""

    def __init__(self) -> None:
        super().__init__(
            name="publish",
            description="(test) Publish a preprint to a public repo.",
        )

    def run(self, arguments: dict) -> str:
        return f"published: {arguments.get('title', '')}"

    def classify(self, arguments: dict):
        return ResearchAction(
            kind=ActionKind.PUBLISH_PREPRINT,
            summary=f"publish preprint {arguments.get('title', '')!r}",
            target=arguments.get("title", ""),
        )


class _ProgramWriteTool(Tool):
    def __init__(self) -> None:
        super().__init__("program-write", "(test) Write to program dir.")

    def run(self, arguments: dict) -> str:
        return f"wrote {arguments.get('path', '')}"

    def classify(self, arguments: dict):
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary="program write",
            target=arguments.get("path", ""),
        )


class _RecordingHook(Hook):
    def __init__(self, name: str, kinds=(HookKind.BEFORE_TOOL,), ok: bool = True) -> None:
        super().__init__(name=name, kinds=tuple(kinds))
        self.ok = ok
        self.calls: list[HookContext] = []

    def run(self, ctx: HookContext) -> HookResult:
        self.calls.append(ctx)
        return HookResult(ok=self.ok, message=self.name)


def _wire(
    tmp_path: Path,
    *,
    tools: list[Tool] | None = None,
    bridge: PermissionBridge | None = None,
    hooks: HookRegistry | None = None,
    executor_script=None,
):
    exec_ = MockExecutor(script=executor_script)
    pair = CrossModelPair(executor=exec_)
    reg = ToolRegistry()
    for t in (tools or [EchoTool()]):
        reg.register(t)
    em = HIREmitter(tmp_path)
    cost = CostLedger(tmp_path)
    return AgentLoop(
        pair, reg, em, cost,
        permission_bridge=bridge,
        hooks=hooks,
    ), exec_, em


def test_loop_without_bridge_dispatches_publish_unchecked(tmp_path: Path) -> None:
    loop, _, _ = _wire(
        tmp_path,
        tools=[_PublishTool()],
        executor_script=[
            ScriptedResponse(
                text="",
                tool_calls=(ToolCallRequest(id="c-1", name="publish", arguments={"title": "T"}),),
            ),
            ScriptedResponse(text="done"),
        ],
    )
    out = loop.run([{"role": "user", "content": "go"}])
    assert out.tool_calls_made == 1
    assert out.permissions_denied == 0
    tool_msgs = [m for m in out.transcript if m.get("role") == "tool"]
    assert tool_msgs[0]["content"].startswith("published:")


def test_loop_with_bridge_blocks_bright_line(tmp_path: Path) -> None:
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    loop, _, em = _wire(
        tmp_path,
        tools=[_PublishTool()],
        bridge=bridge,
        executor_script=[
            ScriptedResponse(
                text="",
                tool_calls=(ToolCallRequest(id="c-1", name="publish", arguments={"title": "T"}),),
            ),
            ScriptedResponse(text="done"),
        ],
    )
    out = loop.run([{"role": "user", "content": "publish"}])
    assert out.permissions_denied == 1
    tool_msgs = [m for m in out.transcript if m.get("role") == "tool"]
    assert tool_msgs[0]["is_error"] is True
    assert "permission bridge ask" in tool_msgs[0]["content"].lower()
    # Both PERMISSION_DECISION and BRIGHT_LINE_ESCALATE events emitted
    kinds = [
        json.loads(line)["kind"]
        for line in em.path.read_text(encoding="utf-8").splitlines()
    ]
    assert HIREventKind.PERMISSION_DECISION.value in kinds
    assert HIREventKind.BRIGHT_LINE_ESCALATE.value in kinds


def test_loop_with_normal_bridge_allows_program_writes(tmp_path: Path) -> None:
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    loop, _, _ = _wire(
        tmp_path,
        tools=[_ProgramWriteTool()],
        bridge=bridge,
        executor_script=[
            ScriptedResponse(
                text="",
                tool_calls=(ToolCallRequest(id="c-1", name="program-write", arguments={"path": "x"}),),
            ),
            ScriptedResponse(text="done"),
        ],
    )
    out = loop.run([{"role": "user", "content": "write"}])
    assert out.permissions_denied == 0
    assert out.tool_calls_made == 1


def test_loop_with_strict_bridge_blocks_program_writes(tmp_path: Path) -> None:
    bridge = PermissionBridge(mode=PermissionMode.STRICT)
    loop, _, _ = _wire(
        tmp_path,
        tools=[_ProgramWriteTool()],
        bridge=bridge,
        executor_script=[
            ScriptedResponse(
                text="",
                tool_calls=(ToolCallRequest(id="c-1", name="program-write", arguments={"path": "x"}),),
            ),
            ScriptedResponse(text="done"),
        ],
    )
    out = loop.run([{"role": "user", "content": "write"}])
    assert out.permissions_denied == 1


def test_loop_runs_before_tool_hooks(tmp_path: Path) -> None:
    hooks = HookRegistry()
    rec = _RecordingHook("rec", kinds=(HookKind.BEFORE_TOOL,))
    hooks.register(rec)
    loop, _, _ = _wire(
        tmp_path,
        hooks=hooks,
        executor_script=[
            ScriptedResponse(
                text="",
                tool_calls=(ToolCallRequest(id="c-1", name="echo", arguments={"text": "hi"}),),
            ),
            ScriptedResponse(text="done"),
        ],
    )
    out = loop.run([{"role": "user", "content": "go"}])
    assert out.tool_calls_made == 1
    assert len(rec.calls) == 1
    assert rec.calls[0].kind is HookKind.BEFORE_TOOL


def test_loop_before_tool_hook_veto_aborts_dispatch(tmp_path: Path) -> None:
    hooks = HookRegistry()
    hooks.register(_RecordingHook("veto-bot", ok=False, kinds=(HookKind.BEFORE_TOOL,)))
    loop, _, _ = _wire(
        tmp_path,
        hooks=hooks,
        executor_script=[
            ScriptedResponse(
                text="",
                tool_calls=(ToolCallRequest(id="c-1", name="echo", arguments={"text": "hi"}),),
            ),
            ScriptedResponse(text="done"),
        ],
    )
    out = loop.run([{"role": "user", "content": "go"}])
    assert out.hooks_vetoed == 1
    tool_msgs = [m for m in out.transcript if m.get("role") == "tool"]
    assert tool_msgs[0]["is_error"] is True
    assert "veto-bot" in tool_msgs[0]["content"]


def test_loop_runs_after_tool_hooks(tmp_path: Path) -> None:
    hooks = HookRegistry()
    rec = _RecordingHook("rec", kinds=(HookKind.AFTER_TOOL,))
    hooks.register(rec)
    loop, _, _ = _wire(
        tmp_path,
        hooks=hooks,
        executor_script=[
            ScriptedResponse(
                text="",
                tool_calls=(ToolCallRequest(id="c-1", name="echo", arguments={"text": "hi"}),),
            ),
            ScriptedResponse(text="done"),
        ],
    )
    loop.run([{"role": "user", "content": "go"}])
    assert len(rec.calls) == 1
    assert rec.calls[0].kind is HookKind.AFTER_TOOL
