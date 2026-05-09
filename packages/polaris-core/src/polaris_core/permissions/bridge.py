"""The Permission Bridge — block 07.

Three input axes:

1. ``PermissionMode``: ``normal`` (default), ``strict`` (ask before
   every side effect), ``yolo`` (skip ASK for non-bright-line, but
   bright-lines still escalate).
2. ``ResearchAction``: the classified attempt.
3. The fixed bright-line list (always escalates regardless of mode).

Output: one ``PermissionDecision`` carrying:

- ``verdict``  ALLOW | ASK | DENY
- ``reason``   short, human-readable
- ``escalation`` set when verdict is ASK on a bright-line

The bridge does not block on ASK — it returns ASK; callers are
responsible for prompting the human (CLI: REPL prompt; daemon: HITL
queue). DENY callers must abort the action.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass

from .actions import ActionKind, ResearchAction
from .bright_lines import BrightLine, BrightLineEscalation, find_bright_line


class PermissionMode(str, enum.Enum):
    """Operator-selected permissiveness."""

    NORMAL = "normal"     # ASK for non-trivial side effects, ALLOW for read-only
    STRICT = "strict"     # ASK for every side effect (mirrors Lyra ask_before_edits)
    YOLO = "yolo"         # ALLOW for non-bright-line; bright-lines still ASK


class PermissionVerdict(str, enum.Enum):
    """The three terminal verdicts."""

    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"


@dataclass(frozen=True)
class PermissionDecision:
    """One bridge verdict.

    ``escalation`` is set iff the action triggered a bright-line.
    Callers MUST emit a ``BRIGHT_LINE_ESCALATE`` HIR event when this is
    set so HITL queues see the request.
    """

    verdict: PermissionVerdict
    action: ResearchAction
    reason: str
    bright_line: BrightLine | None = None
    escalation: BrightLineEscalation | None = None

    @property
    def is_bright_line(self) -> bool:
        return self.bright_line is not None


# Action classes that are always allowed without asking, regardless of mode.
_ALWAYS_ALLOW: frozenset[ActionKind] = frozenset(
    {
        ActionKind.FS_WRITE_SCRATCH,
        ActionKind.NET_GET,
        ActionKind.COMPUTE_LOCAL,
        ActionKind.COMM_DRAFT,
    }
)

# Action classes that are always denied (no mode allows them) — kept empty
# in Phase 1c, but having the slot makes "always-deny" rules trivial to add.
_ALWAYS_DENY: frozenset[ActionKind] = frozenset({ActionKind.FS_WRITE_OUTSIDE})


class PermissionBridge:
    """Stateless decision function. One instance per session is conventional.

    ``pre_approved_kinds`` is the **HITL-confirmation registry**. When
    a human (or test fixture) has already approved a class of side
    effect for the current session, the bridge promotes the verdict to
    ALLOW and still emits the bright-line escalation event for audit.
    Use sparingly: production code should only populate this set after
    the human types ``approve`` at the prompt.
    """

    def __init__(
        self,
        mode: PermissionMode = PermissionMode.NORMAL,
        *,
        pre_approved_kinds: frozenset[ActionKind] | None = None,
    ) -> None:
        self.mode = mode
        self.pre_approved_kinds: frozenset[ActionKind] = (
            pre_approved_kinds or frozenset()
        )

    def decide(self, action: ResearchAction) -> PermissionDecision:
        """Classify ``action`` into a verdict given mode + bright-line list."""
        bright = find_bright_line(action.kind)
        if bright is not None and action.kind in self.pre_approved_kinds:
            return PermissionDecision(
                verdict=PermissionVerdict.ALLOW,
                action=action,
                reason=(
                    f"HITL pre-approved bright-line {bright.code}: "
                    f"{bright.description}"
                ),
                bright_line=bright,
                escalation=BrightLineEscalation(
                    bright_line_code=bright.code,
                    action_summary=action.summary,
                    rationale=bright.rationale,
                    metadata=dict(action.metadata),
                ),
            )
        if bright is not None:
            return self._bright_line_decision(action, bright)
        if action.kind in self.pre_approved_kinds:
            return PermissionDecision(
                verdict=PermissionVerdict.ALLOW,
                action=action,
                reason=(
                    f"HITL pre-approved {action.kind.value}: " f"{action.summary}"
                ),
            )

        if action.kind in _ALWAYS_DENY:
            return PermissionDecision(
                verdict=PermissionVerdict.DENY,
                action=action,
                reason=(
                    f"action kind {action.kind.value!r} is denied by policy "
                    f"(target {action.target!r})"
                ),
            )

        if action.kind in _ALWAYS_ALLOW:
            return PermissionDecision(
                verdict=PermissionVerdict.ALLOW,
                action=action,
                reason=f"{action.kind.value} is read-only or scratch-bounded",
            )

        # Side-effect class beyond the always-allow set; mode decides.
        if self.mode is PermissionMode.YOLO:
            return PermissionDecision(
                verdict=PermissionVerdict.ALLOW,
                action=action,
                reason="yolo mode: non-bright-line side effect auto-approved",
            )
        # NORMAL and STRICT both ASK on side-effect classes; the difference
        # between them is mainly about FS write granularity (NORMAL allows
        # FS_WRITE_PROGRAM without prompt, STRICT asks).
        if self.mode is PermissionMode.NORMAL and action.kind is ActionKind.FS_WRITE_PROGRAM:
            return PermissionDecision(
                verdict=PermissionVerdict.ALLOW,
                action=action,
                reason="normal mode: program-dir writes auto-approved",
            )
        return PermissionDecision(
            verdict=PermissionVerdict.ASK,
            action=action,
            reason=(
                f"{action.kind.value} requires confirmation in "
                f"{self.mode.value} mode"
            ),
        )

    # --- internal -------------------------------------------------------

    @staticmethod
    def _bright_line_decision(
        action: ResearchAction, bright: BrightLine
    ) -> PermissionDecision:
        escalation = BrightLineEscalation(
            bright_line_code=bright.code,
            action_summary=action.summary,
            rationale=bright.rationale,
            metadata=dict(action.metadata),
        )
        return PermissionDecision(
            verdict=PermissionVerdict.ASK,
            action=action,
            reason=f"bright-line {bright.code}: {bright.description}",
            bright_line=bright,
            escalation=escalation,
        )


__all__ = [
    "PermissionBridge",
    "PermissionDecision",
    "PermissionMode",
    "PermissionVerdict",
]
