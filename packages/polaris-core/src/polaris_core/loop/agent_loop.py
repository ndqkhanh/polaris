"""The synchronous agent loop — block 01.

Responsibilities:

1. Drive the cross-model pair (executor + optional reviewer).
2. Dispatch tool calls through the registry.
3. Emit HIR events at every seam (start / step / model.call /
   model.result / tool.call / tool.result / end).
4. Append cost rows to the cost ledger for every model call.
5. Optionally consult the Permission Bridge before side-effecting
   tools (Phase 1c).
6. Optionally fire BEFORE_TOOL / AFTER_TOOL hooks around dispatch
   (Phase 1c).

Out of scope for Phase 1c (later sub-phases):

- Memory reads and writes during the loop (Phase 1b ships the stores;
  the loop only writes graph + ledger when callers ask).
- Skill dispatch (Phase 1d).

The loop is intentionally synchronous. Async wrappers can be added at
the CLI layer; the core stays simple and testable.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..hooks import HookKind, HookRegistry
from ..models import CrossModelPair, ModelResponse, ToolCallRequest
from ..observability import CostEntry, CostLedger, HIREmitter, HIREventKind
from ..permissions import PermissionBridge, PermissionVerdict
from ..tools import ToolCall, ToolRegistry, ToolResult


@dataclass
class LoopConfig:
    """Caps and toggles for one loop run."""

    max_iterations: int = 10
    require_reviewer: bool = False
    executor_tier: str = "fast"
    reviewer_tier: str = "smart"


@dataclass
class LoopOutcome:
    """Result of one ``AgentLoop.run`` invocation."""

    final_text: str
    iterations: int
    tool_calls_made: int
    permissions_denied: int = 0
    hooks_vetoed: int = 0
    review_verdict: str | None = None
    halted_reason: str = "model_finished"
    transcript: list[dict[str, Any]] = field(default_factory=list)


class AgentLoop:
    """The model-tool-observe-repeat core.

    Constructor wires the runtime dependencies. ``run`` drives one
    conversation to completion (max iterations, executor finish, or a
    reviewer reject — whichever comes first).
    """

    def __init__(
        self,
        models: CrossModelPair,
        tools: ToolRegistry,
        emitter: HIREmitter,
        cost: CostLedger,
        config: LoopConfig | None = None,
        permission_bridge: PermissionBridge | None = None,
        hooks: HookRegistry | None = None,
    ) -> None:
        self.models = models
        self.tools = tools
        self.emitter = emitter
        self.cost = cost
        self.config = config or LoopConfig()
        self.permission_bridge = permission_bridge
        self.hooks = hooks
        self._permissions_denied = 0
        self._hooks_vetoed = 0
        if self.config.require_reviewer and not self.models.has_reviewer():
            raise ValueError(
                "LoopConfig.require_reviewer=True but the CrossModelPair "
                "has no reviewer attached."
            )

    # --- public API -----------------------------------------------------

    def run(self, initial_messages: list[dict[str, Any]]) -> LoopOutcome:
        """Drive the loop until the executor finishes or we hit the cap."""
        messages: list[dict[str, Any]] = list(initial_messages)
        self._permissions_denied = 0
        self._hooks_vetoed = 0
        self.emitter.emit(
            HIREventKind.AGENT_LOOP_START,
            {"initial_message_count": len(messages)},
        )

        iterations = 0
        tool_calls_made = 0
        last_text = ""
        halted_reason = "model_finished"

        while iterations < self.config.max_iterations:
            iterations += 1
            self.emitter.emit(
                HIREventKind.AGENT_LOOP_STEP,
                {"iteration": iterations, "message_count": len(messages)},
            )
            response = self._call_executor(messages)
            last_text = response.text
            messages.append(self._executor_message(response))

            if not response.tool_calls:
                # Executor declined to call tools; loop is done.
                break

            tool_calls_made += len(response.tool_calls)
            messages.extend(self._dispatch_tool_calls(response.tool_calls))
        else:
            halted_reason = "max_iterations_hit"

        review_verdict: str | None = None
        if self.models.has_reviewer():
            review_verdict = self._call_reviewer(messages, last_text)

        self.emitter.emit(
            HIREventKind.AGENT_LOOP_END,
            {
                "iterations": iterations,
                "tool_calls_made": tool_calls_made,
                "halted_reason": halted_reason,
                "review_verdict": review_verdict,
            },
        )

        return LoopOutcome(
            final_text=last_text,
            iterations=iterations,
            tool_calls_made=tool_calls_made,
            permissions_denied=self._permissions_denied,
            hooks_vetoed=self._hooks_vetoed,
            review_verdict=review_verdict,
            halted_reason=halted_reason,
            transcript=messages,
        )

    # --- internal seams -------------------------------------------------

    def _call_executor(self, messages: list[dict[str, Any]]) -> ModelResponse:
        manifest = self.tools.manifest()
        self.emitter.emit(
            HIREventKind.MODEL_CALL,
            {
                "purpose": "executor",
                "model_id": self.models.executor.model_id,
                "family": self.models.executor.family.value,
                "tools_offered": [t["name"] for t in manifest],
            },
        )
        response = self.models.executor.generate(messages, tools=manifest or None)
        self._record_cost(response, purpose="executor", tier=self.config.executor_tier)
        self.emitter.emit(
            HIREventKind.MODEL_RESULT,
            {
                "purpose": "executor",
                "tool_calls": [tc.name for tc in response.tool_calls],
                "finish_reason": response.finish_reason,
                "tokens_in": response.usage.tokens_in,
                "tokens_out": response.usage.tokens_out,
            },
        )
        return response

    def _call_reviewer(
        self,
        transcript: list[dict[str, Any]],
        executor_output: str,
    ) -> str:
        if self.models.reviewer is None:  # pragma: no cover — guarded by has_reviewer
            return ""
        self.emitter.emit(
            HIREventKind.MODEL_CALL,
            {
                "purpose": "reviewer",
                "model_id": self.models.reviewer.model_id,
                "family": self.models.reviewer.family.value,
            },
        )
        prompt = [*list(transcript), {"role": "user", "content": "You are the cross-family reviewer. Audit the executor's " "final output below for correctness, faithfulness, and " "scope creep. Reply with one of: 'verdict: supported', " "'verdict: partial', 'verdict: unsupported'.\n\n" f"---\n{executor_output}\n---"}]
        response = self.models.reviewer.generate(prompt, tools=None)
        self._record_cost(response, purpose="reviewer", tier=self.config.reviewer_tier)
        self.emitter.emit(
            HIREventKind.MODEL_RESULT,
            {
                "purpose": "reviewer",
                "finish_reason": response.finish_reason,
                "tokens_in": response.usage.tokens_in,
                "tokens_out": response.usage.tokens_out,
            },
        )
        return response.text.strip()

    def _dispatch_tool_calls(
        self, requests: tuple[ToolCallRequest, ...]
    ) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for req in requests:
            self.emitter.emit(
                HIREventKind.TOOL_CALL,
                {"call_id": req.id, "name": req.name, "arguments": req.arguments},
            )
            tool_call = ToolCall(
                id=req.id, name=req.name, arguments=dict(req.arguments)
            )

            denied = self._maybe_deny_via_bridge(tool_call)
            if denied is not None:
                results.append(self._tool_result_message(denied))
                self._emit_tool_result(denied)
                continue

            vetoed = self._maybe_veto_via_hooks(tool_call, when="before")
            if vetoed is not None:
                results.append(self._tool_result_message(vetoed))
                self._emit_tool_result(vetoed)
                continue

            tool_result = self.tools.dispatch(tool_call)
            # AFTER_TOOL hooks are advisory; veto is logged but not retried.
            if self.hooks is not None:
                _, after_veto = self.hooks.dispatch(
                    HookKind.AFTER_TOOL, tool_result
                )
                if after_veto is not None:
                    self._hooks_vetoed += 1
            self._emit_tool_result(tool_result)
            results.append(self._tool_result_message(tool_result))
        return results

    def _maybe_deny_via_bridge(self, tool_call: ToolCall) -> ToolResult | None:
        """Return a structured failure if the bridge denies/asks; else None."""
        if self.permission_bridge is None:
            return None
        tool = self.tools.get(tool_call.name)
        action = tool.classify(tool_call.arguments)
        if action is None:
            return None
        decision = self.permission_bridge.decide(action)
        self.emitter.emit(
            HIREventKind.PERMISSION_DECISION,
            {
                "tool": tool_call.name,
                "action_kind": action.kind.value,
                "verdict": decision.verdict.value,
                "reason": decision.reason,
                "bright_line": (
                    decision.bright_line.code if decision.bright_line else None
                ),
            },
        )
        if decision.is_bright_line and decision.escalation is not None:
            self.emitter.emit(
                HIREventKind.BRIGHT_LINE_ESCALATE,
                {
                    "code": decision.escalation.bright_line_code,
                    "summary": decision.escalation.action_summary,
                    "rationale": decision.escalation.rationale,
                },
            )
        if decision.verdict is PermissionVerdict.ALLOW:
            return None
        # Both ASK and DENY abort the call in Phase 1c (HITL pump lands later).
        self._permissions_denied += 1
        return ToolResult(
            call_id=tool_call.id,
            name=tool_call.name,
            content=(
                f"permission bridge {decision.verdict.value}: {decision.reason}"
            ),
            is_error=True,
        )

    def _maybe_veto_via_hooks(
        self, tool_call: ToolCall, *, when: str
    ) -> ToolResult | None:
        """Run BEFORE_TOOL hooks (when=='before'); return failure on veto."""
        if self.hooks is None or when != "before":
            return None
        _, vetoed_by = self.hooks.dispatch(HookKind.BEFORE_TOOL, tool_call)
        if vetoed_by is None:
            return None
        self._hooks_vetoed += 1
        return ToolResult(
            call_id=tool_call.id,
            name=tool_call.name,
            content=f"hook {vetoed_by.name!r} vetoed before_tool",
            is_error=True,
        )

    def _emit_tool_result(self, tool_result: ToolResult) -> None:
        self.emitter.emit(
            HIREventKind.TOOL_RESULT,
            {
                "call_id": tool_result.call_id,
                "name": tool_result.name,
                "is_error": tool_result.is_error,
                "content_preview": tool_result.content[:200],
            },
        )

    def _record_cost(
        self,
        response: ModelResponse,
        *,
        purpose: str,
        tier: str,
    ) -> None:
        self.cost.append(
            CostEntry(
                ts=self._latest_emitter_ts(),
                model_id=response.model_id,
                family=response.family.value,
                tier=tier,
                tokens_in=response.usage.tokens_in,
                tokens_out=response.usage.tokens_out,
                cost_usd=response.usage.cost_usd,
                purpose=purpose,
            )
        )

    def _latest_emitter_ts(self) -> float:
        # Emit-and-read pattern keeps cost ts synchronised with the
        # surrounding HIR emission, so a per-call sort is a no-op.
        return self.emitter._last_ts

    @staticmethod
    def _executor_message(response: ModelResponse) -> dict[str, Any]:
        msg: dict[str, Any] = {"role": "assistant", "content": response.text}
        if response.tool_calls:
            msg["tool_calls"] = [
                {"id": tc.id, "name": tc.name, "arguments": tc.arguments}
                for tc in response.tool_calls
            ]
        return msg

    @staticmethod
    def _tool_result_message(result: ToolResult) -> dict[str, Any]:
        return {
            "role": "tool",
            "tool_call_id": result.call_id,
            "name": result.name,
            "is_error": result.is_error,
            "content": result.content,
        }


__all__ = ["AgentLoop", "LoopConfig", "LoopOutcome"]
