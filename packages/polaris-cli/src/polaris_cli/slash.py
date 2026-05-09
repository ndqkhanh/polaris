"""Slash-command registry for the REPL.

Slash commands are pure UI — they manipulate session state (mode, etc)
or print human-readable summaries. They do not invoke the model.

Built-in commands:

    /help              show command list
    /mode <name>       switch active mode
    /skills            list registered skills
    /history           print message history
    /quit              exit the REPL (caller catches `SystemExit`)

Subcommands and aliases are intentionally narrow. Plugins can register
extra commands at session-construction time via ``register()``.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .modes import AraMode, parse_mode

CommandFn = Callable[["object", list[str]], str]


@dataclass(frozen=True)
class SlashCommand:
    """One slash command bound to a function."""

    name: str
    description: str
    handler: CommandFn


class SlashCommandRegistry:
    """Lookup map keyed by command name (without the leading ``/``)."""

    def __init__(self) -> None:
        self._cmds: dict[str, SlashCommand] = {}

    def register(self, cmd: SlashCommand) -> None:
        if cmd.name in self._cmds:
            raise ValueError(f"slash command /{cmd.name} already registered")
        self._cmds[cmd.name] = cmd

    def get(self, name: str) -> SlashCommand:
        return self._cmds[name]

    def has(self, name: str) -> bool:
        return name in self._cmds

    def __len__(self) -> int:
        return len(self._cmds)

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._cmds))

    def all(self) -> tuple[SlashCommand, ...]:
        return tuple(self._cmds[name] for name in self.names())

    def dispatch(self, raw_input: str, session: object) -> str:
        """Dispatch a ``/cmd arg arg`` line; raise KeyError if unknown."""
        parts = raw_input.strip()
        if not parts.startswith("/"):
            raise ValueError("dispatch: input is not a slash command")
        head, *rest = parts[1:].split()
        if head not in self._cmds:
            raise KeyError(head)
        return self._cmds[head].handler(session, rest)


# --- built-in commands ---------------------------------------------------


def _cmd_help(session: object, _args: list[str]) -> str:
    reg: SlashCommandRegistry = getattr(session, "commands")  # noqa: B009
    lines = ["Slash commands:"]
    for cmd in reg.all():
        lines.append(f"  /{cmd.name:14s} {cmd.description}")
    return "\n".join(lines)


def _cmd_mode(session: object, args: list[str]) -> str:
    if not args:
        return f"current mode: {session.mode.value}"  # type: ignore[attr-defined]
    new_mode = parse_mode(args[0])
    session.set_mode(new_mode)  # type: ignore[attr-defined]
    return f"mode -> {new_mode.value}"


def _cmd_skills(session: object, _args: list[str]) -> str:
    engine = getattr(session, "skill_engine", None)
    if engine is None or len(engine) == 0:
        return "no skills registered"
    return "\n".join(
        f"  {s.manifest.name:20s} v{s.manifest.version}  {s.manifest.description}"
        for s in engine.all()
    )


def _cmd_history(session: object, _args: list[str]) -> str:
    msgs = session.history()  # type: ignore[attr-defined]
    if not msgs:
        return "(no messages yet)"
    out = []
    for m in msgs:
        role = m.get("role", "?")
        content = m.get("content", "")
        out.append(f"[{role}] {content}")
    return "\n".join(out)


def _cmd_quit(_session: object, _args: list[str]) -> str:
    raise SystemExit(0)


def build_default_commands() -> SlashCommandRegistry:
    """Build the registry pre-loaded with the built-in commands."""
    reg = SlashCommandRegistry()
    reg.register(SlashCommand("help", "show command list", _cmd_help))
    reg.register(
        SlashCommand(
            "mode",
            f"show or switch mode (one of: {', '.join(m.value for m in AraMode)})",
            _cmd_mode,
        )
    )
    reg.register(SlashCommand("skills", "list registered skills", _cmd_skills))
    reg.register(SlashCommand("history", "print message history", _cmd_history))
    reg.register(SlashCommand("quit", "exit the REPL", _cmd_quit))
    return reg


__all__ = ["SlashCommand", "SlashCommandRegistry", "build_default_commands"]
