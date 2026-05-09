"""Bright-lined skill promotion.

Promotion writes a new SKILL.md to the registry root *and* copies the
companion tools module. The Permission Bridge classifies the action
as :data:`ActionKind.SKILL_PROMOTE`; ``BL-PROMOTE-SKILL`` always
escalates.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from polaris_core.permissions import (
    ActionKind,
    PermissionBridge,
    PermissionDecision,
    PermissionVerdict,
    ResearchAction,
)

from .candidate import CandidateSkill
from .gate import HeldOutResult


@dataclass(frozen=True)
class PromoteOutcome:
    """Returned by :func:`promote_candidate`."""

    candidate_name: str
    target_path: Path | None
    decision: PermissionDecision
    held_out: HeldOutResult
    promoted: bool


def promote_candidate(
    candidate: CandidateSkill,
    held_out: HeldOutResult,
    target_root: Path | str,
    *,
    bridge: PermissionBridge,
    extra_metadata: dict[str, Any] | None = None,
) -> PromoteOutcome:
    """Attempt to promote ``candidate``.

    Three-stage gate:

    1. ``held_out.pass_`` must be true; otherwise we never even ask
       the bridge.
    2. The bridge must return ALLOW for ``SKILL_PROMOTE``.
    3. We write to disk only after both pass.
    """
    if not held_out.pass_:
        # Build a synthetic decision so callers always have one to log.
        bridge_decision = bridge.decide(
            ResearchAction(
                kind=ActionKind.SKILL_PROMOTE,
                summary=f"promote {candidate.name!r} (rejected by held-out eval)",
                target=str(target_root),
                metadata=dict(extra_metadata or {}),
            )
        )
        return PromoteOutcome(
            candidate_name=candidate.name,
            target_path=None,
            decision=bridge_decision,
            held_out=held_out,
            promoted=False,
        )

    decision = bridge.decide(
        ResearchAction(
            kind=ActionKind.SKILL_PROMOTE,
            summary=f"promote auto-skill {candidate.name!r}",
            target=str(target_root),
            metadata=dict(extra_metadata or {}),
        )
    )
    if decision.verdict is not PermissionVerdict.ALLOW:
        return PromoteOutcome(
            candidate_name=candidate.name,
            target_path=None,
            decision=decision,
            held_out=held_out,
            promoted=False,
        )

    target = Path(target_root) / candidate.name
    target.mkdir(parents=True, exist_ok=True)
    (target / "SKILL.md").write_text(candidate.skill_md, encoding="utf-8")
    # We don't generate live tools.py — promotion only ships the SKILL.md
    # and a stub tools.py noting the proposed surface so a human can fill
    # it in. This keeps the runtime safe (no eval of LLM-generated code).
    stub = (
        '"""Auto-proposed tools stub — fill in before use."""\n'
        "from __future__ import annotations\n\n"
        f"# Proposed tool surface: {list(candidate.tools_summary)}\n"
        "# Promotion approved by HITL; please replace this stub with\n"
        "# concrete Tool subclasses before registering in production.\n"
    )
    (target / "tools.py").write_text(stub, encoding="utf-8")
    return PromoteOutcome(
        candidate_name=candidate.name,
        target_path=target,
        decision=decision,
        held_out=held_out,
        promoted=True,
    )


__all__ = ["PromoteOutcome", "promote_candidate"]
