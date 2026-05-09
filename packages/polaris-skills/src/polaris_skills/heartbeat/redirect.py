"""Redirect cycle callback — surface a pivot intent when heuristics underperform.

Reads the ReasoningBank's top-N entries; if a configurable share of
recent heuristics carry negative scores, returns a ``CycleResult`` with
``pivot_nodes`` set to the count of underperforming entries. Actual
backlog pivoting is the domain of v2.3 P34 — v2.2's job is the
*signal*, not the action.

Bright-line: ``BL-HEARTBEAT-REDIRECT`` (declared in the v2.2 plan §2
P28) requires HITL when ``pivot_nodes > 3``. The callback honours the
threshold by setting ``ok=False`` past the cap so the daemon's HIR
event row records the trip; the bridge wires the actual escalation
when an action-side pivot is implemented in v2.3.
"""
from __future__ import annotations

from pathlib import Path

from polaris_core.memory.reasoning_bank.store import ReasoningBank
from polaris_daemon import CycleCallback, CycleKind, CycleResult


_DEFAULT_TOP_N: int = 10
_DEFAULT_PIVOT_HITL_THRESHOLD: int = 3


def make_redirect_callback(
    bank: ReasoningBank,
    *,
    top_n: int = _DEFAULT_TOP_N,
    hitl_threshold: int = _DEFAULT_PIVOT_HITL_THRESHOLD,
    underperform_score: int = 0,
) -> CycleCallback:
    """Return a CycleCallback that emits a pivot intent.

    A heuristic is "underperforming" when its score is *less than*
    ``underperform_score`` (default 0 — strictly negative). The
    callback returns ``ok=False`` once ``pivot_nodes > hitl_threshold``
    so the daemon records a trip on ``BL-HEARTBEAT-REDIRECT``.
    """

    def _redirect(_program_dir: Path) -> CycleResult:
        # We exclude the heartbeat-reflect tag because those entries
        # are liveness markers, not heuristics, and never carry
        # success/failure signals.
        recent = bank.top_n(n=top_n)
        underperformers = [
            e for e in recent
            if "heartbeat-reflect" not in e.tags
            and e.score < underperform_score
            and (e.positive_signals + e.negative_signals) > 0
        ]
        pivot_nodes = len(underperformers)
        if pivot_nodes == 0:
            return CycleResult(
                kind=CycleKind.REDIRECT,
                ok=True,
                pivot_nodes=0,
                detail="redirect: no-pivot-needed",
            )
        if pivot_nodes > hitl_threshold:
            return CycleResult(
                kind=CycleKind.REDIRECT,
                ok=False,
                pivot_nodes=pivot_nodes,
                detail=(
                    f"BL-HEARTBEAT-REDIRECT: pivot_nodes={pivot_nodes} "
                    f"exceeds threshold={hitl_threshold}; HITL required"
                ),
                extra={
                    "bright_line": "BL-HEARTBEAT-REDIRECT",
                    "threshold": hitl_threshold,
                },
            )
        return CycleResult(
            kind=CycleKind.REDIRECT,
            ok=True,
            pivot_nodes=pivot_nodes,
            detail=f"redirect: pivot-intent pivot_nodes={pivot_nodes}",
            extra={"underperformer_ids": [e.id for e in underperformers]},
        )

    return _redirect


__all__ = ["make_redirect_callback"]
