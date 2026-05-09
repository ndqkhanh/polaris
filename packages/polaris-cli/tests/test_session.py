"""Phase 1e: Session integration tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_cli import AraMode, Session, SessionConfig
from polaris_core.models import (
    CrossModelPair,
    MockExecutor,
    ScriptedResponse,
    ToolCallRequest,
)
from polaris_core.permissions import PermissionMode


def _session(
    tmp_path: Path,
    *,
    initial_mode: AraMode = AraMode.EDIT_AUTOMATICALLY,
    executor_script=None,
) -> Session:
    cfg = SessionConfig(program_dir=tmp_path, initial_mode=initial_mode)
    pair = CrossModelPair(executor=MockExecutor(script=executor_script))
    return Session(cfg, models=pair)


def test_session_starts_with_configured_mode(tmp_path: Path) -> None:
    s = _session(tmp_path, initial_mode=AraMode.PLAN_MODE)
    assert s.mode is AraMode.PLAN_MODE
    assert s.permission_bridge.mode is PermissionMode.NORMAL


def test_set_mode_updates_bridge_too(tmp_path: Path) -> None:
    s = _session(tmp_path, initial_mode=AraMode.EDIT_AUTOMATICALLY)
    s.set_mode(AraMode.ASK_BEFORE_EDITS)
    assert s.mode is AraMode.ASK_BEFORE_EDITS
    assert s.permission_bridge.mode is PermissionMode.STRICT


def test_ask_runs_one_turn_and_returns_executor_text(tmp_path: Path) -> None:
    s = _session(
        tmp_path,
        executor_script=[ScriptedResponse(text="hello back")],
    )
    reply = s.ask("hi")
    assert reply == "hello back"
    history = s.history()
    assert [m["role"] for m in history] == ["user", "assistant"]
    assert history[0]["content"] == "hi"
    assert history[1]["content"] == "hello back"


def test_ask_handles_empty_executor_reply(tmp_path: Path) -> None:
    # Executor returns empty text and no tool calls — session should
    # not blow up; reply becomes "(no reply)" sentinel.
    s = _session(tmp_path, executor_script=[ScriptedResponse(text="")])
    reply = s.ask("anything")
    assert reply == "(no reply)"


def test_ask_dispatches_slash_command(tmp_path: Path) -> None:
    s = _session(tmp_path)
    out = s.ask("/mode")
    assert "current mode" in out


def test_slash_mode_switch_updates_session(tmp_path: Path) -> None:
    s = _session(tmp_path)
    out = s.ask("/mode plan_mode")
    assert "plan_mode" in out
    assert s.mode is AraMode.PLAN_MODE


def test_ask_in_auto_mode_routes_planning_prompt_temporarily(tmp_path: Path) -> None:
    pair = CrossModelPair(executor=MockExecutor(script=[ScriptedResponse(text="ok")]))
    cfg = SessionConfig(program_dir=tmp_path, initial_mode=AraMode.AUTO_MODE)
    s = Session(cfg, models=pair)
    s.ask("Outline a survey on diffusion models")
    # After the turn, mode reverts back to AUTO_MODE
    assert s.mode is AraMode.AUTO_MODE


def test_ask_in_auto_mode_includes_router_reason_in_system_prompt(tmp_path: Path) -> None:
    exec_ = MockExecutor(script=[ScriptedResponse(text="ok")])
    pair = CrossModelPair(executor=exec_)
    cfg = SessionConfig(program_dir=tmp_path, initial_mode=AraMode.AUTO_MODE)
    s = Session(cfg, models=pair)
    s.ask("Train a small ResNet")
    # The first call's first message should be a system prompt with
    # the router reason appended.
    first_call = exec_.calls[0]
    msgs, _ = first_call
    system_msg = msgs[0]
    assert system_msg["role"] == "system"
    assert "auto-router" in system_msg["content"]
    assert "execute" in system_msg["content"]


def test_unknown_slash_command_raises_keyerror(tmp_path: Path) -> None:
    s = _session(tmp_path)
    with pytest.raises(KeyError):
        s.ask("/nope")


def test_slash_quit_raises_system_exit(tmp_path: Path) -> None:
    s = _session(tmp_path)
    with pytest.raises(SystemExit):
        s.ask("/quit")


def test_session_writes_events_under_program_dir(tmp_path: Path) -> None:
    s = _session(tmp_path)
    s.ask("hi")
    events_dir = tmp_path / ".polaris" / "events"
    assert (events_dir / "events.jsonl").exists()
    assert (events_dir / "cost.jsonl").exists()


def test_session_tool_dispatch_runs_through_loop(tmp_path: Path) -> None:
    from polaris_core.tools import EchoTool

    pair = CrossModelPair(
        executor=MockExecutor(
            script=[
                ScriptedResponse(
                    text="",
                    tool_calls=(
                        ToolCallRequest(id="c-1", name="echo", arguments={"text": "hi"}),
                    ),
                ),
                ScriptedResponse(text="done"),
            ]
        )
    )
    cfg = SessionConfig(program_dir=tmp_path)
    s = Session(cfg, models=pair)
    s.tools.register(EchoTool())
    reply = s.ask("echo something")
    assert reply == "done"
