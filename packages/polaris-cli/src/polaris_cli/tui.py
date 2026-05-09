"""Polaris TUI — wraps the existing Polaris session in the harness-tui shell.

The Polaris core runs in-process; this TUI dispatches each user line to
`Session.ask(...)` via a CallableTransport-style wrapper backed by an
asyncio queue. Slash commands are passed through to the session's own
slash dispatcher so the existing Polaris commands keep working.
"""
from __future__ import annotations

import asyncio
import os
import sys
import uuid
from pathlib import Path
from typing import Optional

import click
from harness_tui import HarnessApp, ProjectConfig
from harness_tui import events
from harness_tui.transport import Transport, MockTransport

from . import __version__
from .modes import DEFAULT_MODE, parse_mode
from .session import Session, SessionConfig
from .tui_theme import polaris_theme


class PolarisInProcTransport(Transport):
    """Runs each user turn through Polaris's in-process Session.ask()."""

    name = "polaris-inproc"

    def __init__(self, session: Session) -> None:
        self.session = session
        self._queue: asyncio.Queue[events.Event] = asyncio.Queue()
        self._seq = 0

    async def _put(self, event: events.Event) -> None:
        self._seq += 1
        event.seq = self._seq
        await self._queue.put(event)

    async def submit(self, user_text: str, *, mode: str = "default") -> str:
        turn_id = f"t_{uuid.uuid4().hex[:8]}"
        asyncio.create_task(self._run(turn_id, user_text, mode))
        return turn_id

    async def _run(self, turn_id: str, user_text: str, mode: str) -> None:
        await self._put(events.TurnStarted(turn_id=turn_id, user_text=user_text))
        try:
            reply = await asyncio.get_event_loop().run_in_executor(
                None, self.session.ask, user_text
            )
        except Exception as exc:  # pragma: no cover — defensive
            reply = f"error: {exc}"
        for chunk in [reply[i:i + 64] for i in range(0, len(reply), 64)] or [""]:
            await self._put(events.TextDelta(turn_id=turn_id, text=chunk))
            await asyncio.sleep(0.01)
        await self._put(events.TurnFinished(turn_id=turn_id, stop_reason="end_turn"))

    async def stream(self):
        while True:
            yield await self._queue.get()


@click.command()
@click.option("--mode", default=DEFAULT_MODE.value, help="Initial mode.")
@click.option("--program-dir", default=str(Path.cwd()),
              help="Program directory (default: cwd).")
@click.option("--mock", is_flag=True, help="Use MockTransport (no Polaris session).")
@click.option("--serve", is_flag=True,
              help="Run the TUI in a browser via textual-serve.")
@click.option("--port", type=int, default=8000, help="Web mode port (with --serve).")
@click.option("--host", default="127.0.0.1", help="Web mode host (with --serve).")
def main(mode: str, program_dir: str, mock: bool, serve: bool, port: int, host: str) -> None:
    """Open the Polaris TUI."""
    if serve:
        from harness_tui.serve import serve_app, make_module_command

        flags = []
        if mock:
            flags.append("--mock")
        serve_app(
            command=make_module_command("polaris_cli.tui", " ".join(flags)),
            host=host, port=port,
            title="polaris-cli",
        )
        return
    if mock:
        transport = MockTransport()
    else:
        try:
            cfg = SessionConfig(program_dir=Path(program_dir), initial_mode=parse_mode(mode))
            session = Session(cfg)
            transport = PolarisInProcTransport(session)
        except Exception as exc:
            click.echo(f"polaris-tui: failed to start session ({exc}); falling back to mock",
                       err=True)
            transport = MockTransport()

    proj_cfg = ProjectConfig(
        name="polaris",
        description=f"Polaris v{__version__} — autonomous research and insight",
        theme=polaris_theme(),
        transport=transport,
        model=os.environ.get("POLARIS_MODEL", "auto"),
        working_dir=program_dir,
    )
    app = HarnessApp(proj_cfg)
    app.run()
    summary = getattr(app, "last_exit_summary", None)
    if summary:
        click.echo(summary.render())


if __name__ == "__main__":  # pragma: no cover
    main()
