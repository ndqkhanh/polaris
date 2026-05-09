"""CodeAgent dispatcher — code-as-tool-call execution (v2.4 P38)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .sandbox import NetworkRefusal, Sandbox, SandboxFsRefusal


@dataclass(frozen=True)
class CodeRunResult:
    """Outcome of one ``CodeAgentDispatcher.run`` call."""

    ok: bool
    locals_after: dict[str, Any]
    bright_line: str | None
    reason: str


@dataclass
class CodeAgentDispatcher:
    """Run code in a sandbox; surface BL-* trips as structured data."""

    sandbox: Sandbox

    def run(self, code: str, *, locals: dict[str, Any] | None = None) -> CodeRunResult:
        try:
            locals_after = self.sandbox.execute(code, locals=locals)
        except NetworkRefusal as exc:
            return CodeRunResult(
                ok=False, locals_after={}, bright_line=exc.bright_line,
                reason=str(exc),
            )
        except SandboxFsRefusal as exc:
            return CodeRunResult(
                ok=False, locals_after={}, bright_line=exc.bright_line,
                reason=str(exc),
            )
        except Exception as exc:                       # noqa: BLE001 — surface
            return CodeRunResult(
                ok=False, locals_after={}, bright_line=None,
                reason=f"code-agent: {exc!r}",
            )
        return CodeRunResult(
            ok=True, locals_after=locals_after, bright_line=None,
            reason="code-agent: ok",
        )


__all__ = ["CodeAgentDispatcher", "CodeRunResult"]
