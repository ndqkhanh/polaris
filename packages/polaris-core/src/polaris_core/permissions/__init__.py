"""Permission Bridge — block 07.

Public API:

    from polaris_core.permissions import (
        PermissionBridge,
        PermissionDecision,
        PermissionMode,
        ResearchAction,
        ActionKind,
        BrightLine,
        BrightLineEscalation,
        BRIGHT_LINES,
    )

Bridge resolves an attempted ``ResearchAction`` against the configured
mode and the bright-line list (block 14) and returns one of three
verdicts: ALLOW, ASK, DENY. The runtime never bypasses the bridge for
side-effecting tools — ASK and DENY both abort the call; ASK additionally
emits an escalation event for the human-in-the-loop layer.
"""
from __future__ import annotations

from .actions import ActionKind, ResearchAction
from .bridge import (
    PermissionBridge,
    PermissionDecision,
    PermissionMode,
    PermissionVerdict,
)
from .bright_lines import BRIGHT_LINES, BrightLine, BrightLineEscalation

__all__ = [
    "BRIGHT_LINES",
    "ActionKind",
    "BrightLine",
    "BrightLineEscalation",
    "PermissionBridge",
    "PermissionDecision",
    "PermissionMode",
    "PermissionVerdict",
    "ResearchAction",
]
