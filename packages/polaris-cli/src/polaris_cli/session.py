"""Polaris interactive session.

Holds mode state, message history, the cross-model pair, the bridge,
the hook bus, and the loop. ``ask`` runs one turn end-to-end:

1. If the input is a slash command, dispatch and return immediately.
2. Build the message envelope (history + current prompt + per-mode
   system prompt).
3. If mode is auto_mode, classify the prompt and re-dispatch under the
   chosen target mode.
4. Otherwise, run the loop and append the executor's reply to history.

The session never exits on its own — the REPL caller handles ``SystemExit``
from ``/quit``.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from polaris_core.hooks import HookRegistry
from polaris_core.loop import AgentLoop, LoopConfig, LoopOutcome
from polaris_core.models import CrossModelPair, MockExecutor
from polaris_core.observability import CostLedger, HIREmitter
from polaris_core.permissions import PermissionBridge
from polaris_core.tools import ToolRegistry

from .modes import (
    DEFAULT_MODE,
    AraMode,
    classify_for_auto_mode,
    permission_mode_for,
    system_prompt_for,
)
from .slash import SlashCommandRegistry, build_default_commands


@dataclass
class SessionConfig:
    """Construction-time toggles for ``Session``."""

    program_dir: Path
    initial_mode: AraMode = DEFAULT_MODE
    use_reviewer: bool = False
    max_iterations: int = 8


class Session:
    """One REPL session backed by the agent loop.

    The session owns its emitter, cost ledger, bridge, and hook bus so
    that two sessions in the same program directory don't fight each
    other for log handles.
    """

    def __init__(
        self,
        config: SessionConfig,
        models: CrossModelPair | None = None,
        tool_registry: ToolRegistry | None = None,
        hook_registry: HookRegistry | None = None,
        skill_engine: object | None = None,
    ) -> None:
        self.config = config
        self._mode = config.initial_mode
        self._history: list[dict[str, Any]] = []

        self.commands: SlashCommandRegistry = build_default_commands()
        self.skill_engine = skill_engine

        self.models = models or CrossModelPair(executor=MockExecutor())
        self.tools = tool_registry or ToolRegistry()
        self.emitter = HIREmitter(config.program_dir / ".polaris" / "events")
        self.cost = CostLedger(config.program_dir / ".polaris" / "events")

        self.permission_bridge = PermissionBridge(mode=permission_mode_for(self._mode))
        self.hooks = hook_registry or HookRegistry()

        self.loop = AgentLoop(
            self.models,
            self.tools,
            self.emitter,
            self.cost,
            config=LoopConfig(
                max_iterations=config.max_iterations,
                require_reviewer=config.use_reviewer,
            ),
            permission_bridge=self.permission_bridge,
            hooks=self.hooks,
        )

    # --- mode ------------------------------------------------------------

    @property
    def mode(self) -> AraMode:
        return self._mode

    def set_mode(self, mode: AraMode) -> None:
        self._mode = mode
        self.permission_bridge.mode = permission_mode_for(mode)

    # --- history ---------------------------------------------------------

    def history(self) -> tuple[dict[str, Any], ...]:
        return tuple(self._history)

    def reset_history(self) -> None:
        self._history.clear()

    # --- main turn -------------------------------------------------------

    def ask(self, user_input: str) -> str:
        """Run one turn. If ``user_input`` is a slash command, dispatch it.

        Returns the human-visible string (executor reply or command output).
        """
        text = user_input.strip()
        if text.startswith("/"):
            return self.commands.dispatch(text, self)

        active_mode, reason = self._resolve_active_mode(text)
        prior_mode = self._mode
        if active_mode is not self._mode:
            self.set_mode(active_mode)
        try:
            outcome = self._run_one_turn(text, active_mode, route_reason=reason)
        finally:
            if active_mode is not prior_mode:
                self.set_mode(prior_mode)
        return outcome.final_text or "(no reply)"

    # --- internal --------------------------------------------------------

    def _resolve_active_mode(self, prompt: str) -> tuple[AraMode, str | None]:
        """Resolve the actual mode for ``prompt`` (auto_mode router included)."""
        if self._mode is not AraMode.AUTO_MODE:
            return self._mode, None
        target, reason = classify_for_auto_mode(prompt)
        # AUTO_MODE never recursively routes back to AUTO_MODE.
        if target is AraMode.AUTO_MODE:  # pragma: no cover — defensive
            target = AraMode.PLAN_MODE
        return target, reason

    def _run_one_turn(
        self,
        prompt: str,
        active_mode: AraMode,
        *,
        route_reason: str | None,
    ) -> LoopOutcome:
        system_msg: dict[str, Any] = {
            "role": "system",
            "content": system_prompt_for(active_mode),
        }
        if route_reason is not None:
            system_msg["content"] += (
                f"\n\n(auto-router: {route_reason})"
            )
        user_msg = {"role": "user", "content": prompt}
        envelope = [system_msg, *self._history, user_msg]
        outcome = self.loop.run(envelope)
        # Append the *user* turn and the executor's *final* reply to
        # history; intermediate tool calls are preserved in the
        # transcript on the LoopOutcome and in the JSONL HIR file.
        self._history.append(user_msg)
        if outcome.final_text:
            self._history.append({"role": "assistant", "content": outcome.final_text})
        return outcome


__all__ = ["Session", "SessionConfig"]
