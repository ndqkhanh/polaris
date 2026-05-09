"""Phase 1e: slash-command registry tests."""
from __future__ import annotations

import pytest

from polaris_cli.slash import SlashCommand, SlashCommandRegistry, build_default_commands


def test_default_registry_has_canonical_commands() -> None:
    reg = build_default_commands()
    assert {"help", "mode", "skills", "history", "quit"}.issubset(set(reg.names()))


def test_register_duplicate_raises() -> None:
    reg = SlashCommandRegistry()

    def _h(_s: object, _a: list) -> str:
        return "ok"

    reg.register(SlashCommand("foo", "d", _h))
    with pytest.raises(ValueError):
        reg.register(SlashCommand("foo", "d", _h))


def test_dispatch_unknown_raises_keyerror() -> None:
    reg = build_default_commands()
    with pytest.raises(KeyError):
        reg.dispatch("/nope", session=object())


def test_dispatch_non_slash_raises_value_error() -> None:
    reg = build_default_commands()
    with pytest.raises(ValueError):
        reg.dispatch("nope", session=object())


def test_quit_command_raises_system_exit() -> None:
    reg = build_default_commands()
    with pytest.raises(SystemExit):
        reg.dispatch("/quit", session=object())


def test_help_lists_every_command() -> None:
    reg = build_default_commands()

    class _S:
        commands = reg

    out = reg.dispatch("/help", session=_S())
    for name in ("help", "mode", "skills", "history", "quit"):
        assert f"/{name}" in out
