"""Polaris CLI — interactive REPL for the polymath research assistant.

Public API:

    from polaris_cli import (
        AraMode,
        Session,
        SessionConfig,
        SlashCommand,
        SlashCommandRegistry,
        classify_for_auto_mode,
    )

The CLI is a thin shell over the agent loop (block 01). It owns the
mode taxonomy (block 11), slash-command UX, and the auto_mode router.
LLM provider selection happens at session construction; the loop and
memory are shared with the daemon (block 13) so a session and a daemon
can run side-by-side against the same program.
"""
from __future__ import annotations

__version__ = "0.1.0"

from .modes import (
    DEFAULT_MODE,
    LEGACY_ALIASES,
    AraMode,
    classify_for_auto_mode,
    system_prompt_for,
)
from .session import Session, SessionConfig
from .slash import SlashCommand, SlashCommandRegistry, build_default_commands

__all__ = [
    "DEFAULT_MODE",
    "LEGACY_ALIASES",
    "AraMode",
    "Session",
    "SessionConfig",
    "SlashCommand",
    "SlashCommandRegistry",
    "__version__",
    "build_default_commands",
    "classify_for_auto_mode",
    "system_prompt_for",
]
