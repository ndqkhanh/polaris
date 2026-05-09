"""Polaris CLI entry point.

Three modes of invocation:

    polaris --version           print version and exit
    polaris --once "PROMPT"     run a single turn against the default mock
                              session and exit
    polaris                      start the interactive REPL

The REPL is intentionally minimal — production use will plug in real
LLM providers via Phase 2 work.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__
from .modes import DEFAULT_MODE, AraMode, parse_mode
from .session import Session, SessionConfig


def _build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="polaris",
        description="Polaris — Autonomous Research and Insight Agent",
    )
    p.add_argument("--version", action="store_true", help="print version and exit")
    p.add_argument(
        "--once",
        metavar="PROMPT",
        help="run a single turn against the default session and exit",
    )
    p.add_argument(
        "--tui",
        action="store_true",
        help="open the Polaris TUI shell (harness-tui based)",
    )
    p.add_argument(
        "--mode",
        default=DEFAULT_MODE.value,
        help="initial mode: " + ", ".join(m.value for m in AraMode),
    )
    p.add_argument(
        "--program-dir",
        default=str(Path.cwd()),
        help="program directory (default: cwd)",
    )
    return p


def _make_session(args: argparse.Namespace) -> Session:
    try:
        mode = parse_mode(args.mode)
    except ValueError as exc:
        print(f"polaris: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
    cfg = SessionConfig(program_dir=Path(args.program_dir), initial_mode=mode)
    return Session(cfg)


def _run_repl(session: Session) -> int:
    print(f"Polaris v{__version__} — mode: {session.mode.value}")
    print("Type /help for commands, /quit to exit.")
    while True:
        try:
            line = input("polaris> ")
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not line.strip():
            continue
        try:
            reply = session.ask(line)
        except SystemExit as exc:
            return int(exc.code or 0)
        except KeyError as exc:
            print(f"unknown command: /{exc.args[0]}")
            continue
        except (ValueError, RuntimeError) as exc:
            print(f"error: {exc}")
            continue
        print(reply)


def main(argv: list[str] | None = None) -> int:
    args = _build_argparser().parse_args(argv)
    if args.version:
        print(f"polaris {__version__}")
        return 0
    if args.tui:
        from .tui import main as tui_main

        tui_main(["--mode", args.mode, "--program-dir", args.program_dir],
                 standalone_mode=False)
        return 0
    session = _make_session(args)
    if args.once:
        try:
            print(session.ask(args.once))
        except SystemExit as exc:
            return int(exc.code or 0)
        return 0
    if not sys.stdin.isatty() and not os.environ.get("ARA_FORCE_REPL"):
        # Avoid blocking on input() in non-interactive environments
        # (CI runners, pipes). Prefer --once for scripted usage.
        print("polaris: stdin is not a tty; use --once 'PROMPT' for scripted runs.")
        return 2
    return _run_repl(session)


if __name__ == "__main__":   # pragma: no cover — module entry point
    sys.exit(main())
