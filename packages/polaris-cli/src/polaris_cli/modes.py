"""The four modes — block 11.

This is Polaris's permission-flavoured taxonomy, structurally identical to
Lyra v3.6 but with prompts adapted for research rather than code editing.

- ``edit_automatically`` : default. Side-effecting tools run without
  per-call confirmation, except bright-line actions (block 14) which
  always escalate.
- ``ask_before_edits``   : every side-effect class asks. Mirrors
  ``PermissionMode.STRICT``.
- ``plan_mode``          : read-only. The loop refuses to register
  side-effecting tools.
- ``auto_mode``          : router. Heuristic classifies the prompt and
  re-dispatches it under one of the above.
"""
from __future__ import annotations

import enum
import re
from dataclasses import dataclass

from polaris_core.permissions import PermissionMode


class AraMode(str, enum.Enum):
    """The four Polaris operator modes."""

    EDIT_AUTOMATICALLY = "edit_automatically"
    ASK_BEFORE_EDITS = "ask_before_edits"
    PLAN_MODE = "plan_mode"
    AUTO_MODE = "auto_mode"


DEFAULT_MODE: AraMode = AraMode.EDIT_AUTOMATICALLY


# Polaris is a fresh project, so there are no historical mode names to
# remap. The map is kept here so future v2 renames have an obvious
# place to land.
LEGACY_ALIASES: dict[str, AraMode] = {}


_PERMISSION_MODE_BY_MODE: dict[AraMode, PermissionMode] = {
    AraMode.EDIT_AUTOMATICALLY: PermissionMode.NORMAL,
    AraMode.ASK_BEFORE_EDITS: PermissionMode.STRICT,
    # plan_mode does not consult the bridge for side-effects since the
    # CLI refuses to register side-effecting tools in this mode; if a
    # bridge IS attached, NORMAL is the right default for read-only.
    AraMode.PLAN_MODE: PermissionMode.NORMAL,
    # auto_mode is a router; permission_mode is irrelevant here. The
    # router re-dispatches to a real mode whose permission_mode applies.
    AraMode.AUTO_MODE: PermissionMode.NORMAL,
}


def permission_mode_for(mode: AraMode) -> PermissionMode:
    """Map ``AraMode`` to the corresponding ``PermissionMode``."""
    return _PERMISSION_MODE_BY_MODE[mode]


_PROMPTS: dict[AraMode, str] = {
    AraMode.EDIT_AUTOMATICALLY: (
        "You are Polaris in EDIT_AUTOMATICALLY mode. Side-effecting tools "
        "run without per-call confirmation EXCEPT bright-line actions "
        "(publish, mass-email, delete primary data, big compute) which "
        "always escalate to the human. Prefer fast, scratch-bounded "
        "iteration. Always log evidence to the Provenance Ledger before "
        "emitting any factual claim."
    ),
    AraMode.ASK_BEFORE_EDITS: (
        "You are Polaris in ASK_BEFORE_EDITS mode. EVERY side-effecting "
        "tool requires explicit human approval. Read-only research "
        "(literature lookup, evidence collection, in-memory analysis) "
        "is allowed. When you reach a write boundary, summarise the "
        "intent and the surface area before requesting confirmation."
    ),
    AraMode.PLAN_MODE: (
        "You are Polaris in PLAN_MODE. You may read, search, summarise, "
        "draft, and reason — but you may NOT execute any side effect: "
        "no writes, no submissions, no compute runs. Produce a written "
        "plan and let the human switch you to an edit mode to execute."
    ),
    AraMode.AUTO_MODE: (
        "You are Polaris in AUTO_MODE. The router has classified the user's "
        "prompt and dispatched it to one of the other three modes; this "
        "system prompt is shown only when no router rule matches. "
        "Default to PLAN_MODE behaviour: read, summarise, plan."
    ),
}


def system_prompt_for(mode: AraMode) -> str:
    """Stable, model-facing system prompt for ``mode``."""
    return _PROMPTS[mode]


def parse_mode(value: str) -> AraMode:
    """Parse a string into an ``AraMode``, accepting legacy aliases."""
    key = value.strip().lower()
    if key in LEGACY_ALIASES:
        return LEGACY_ALIASES[key]
    try:
        return AraMode(key)
    except ValueError as exc:
        valid = ", ".join(m.value for m in AraMode)
        raise ValueError(
            f"unknown mode {value!r}; expected one of: {valid}"
        ) from exc


# --- auto_mode router ------------------------------------------------------


@dataclass(frozen=True)
class _RouterRule:
    """One heuristic rule. ``pattern`` is matched case-insensitively."""

    pattern: re.Pattern[str]
    mode: AraMode
    label: str


# Order matters — first match wins. Patterns are conservative (anchored
# to whole words / phrases) to avoid grabbing accidental substrings.
_ROUTER_RULES: tuple[_RouterRule, ...] = (
    _RouterRule(
        pattern=re.compile(r"\b(plan|design|outline|sketch|propose)\b", re.I),
        mode=AraMode.PLAN_MODE,
        label="planning verb",
    ),
    _RouterRule(
        pattern=re.compile(
            r"\b(publish|submit|email|send|push|deploy|delete)\b", re.I
        ),
        mode=AraMode.ASK_BEFORE_EDITS,
        label="dangerous verb",
    ),
    _RouterRule(
        pattern=re.compile(
            r"\b(survey|review|read|summarise|summarize|search|explain|"
            r"compare|investigate|analy[sz]e)\b",
            re.I,
        ),
        mode=AraMode.PLAN_MODE,
        label="read verb",
    ),
    _RouterRule(
        pattern=re.compile(
            r"\b(write|create|generate|build|implement|run|execute|fix|"
            r"refactor|fit|train|evaluate)\b",
            re.I,
        ),
        mode=AraMode.EDIT_AUTOMATICALLY,
        label="execute verb",
    ),
)


def classify_for_auto_mode(prompt: str) -> tuple[AraMode, str]:
    """Classify ``prompt`` for the auto_mode router.

    Returns ``(target_mode, reason)``. If no rule matches, returns
    ``(PLAN_MODE, "no-rule-default-to-plan")`` — Polaris errs toward
    planning rather than acting when intent is unclear.
    """
    text = prompt.strip()
    if not text:
        return AraMode.PLAN_MODE, "empty-prompt-default-to-plan"
    for rule in _ROUTER_RULES:
        if rule.pattern.search(text):
            return rule.mode, f"matched:{rule.label}"
    return AraMode.PLAN_MODE, "no-rule-default-to-plan"


__all__ = [
    "DEFAULT_MODE",
    "LEGACY_ALIASES",
    "AraMode",
    "classify_for_auto_mode",
    "parse_mode",
    "permission_mode_for",
    "system_prompt_for",
]
