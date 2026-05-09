"""Skill auto-creator — block 18 (P7b).

Watches the HIR event log for repeating tool-use patterns and proposes
candidate skills. Promotion is bright-lined under
``BL-PROMOTE-SKILL`` so a human always approves the new SKILL.md
before it lands in a global registry.
"""
from __future__ import annotations

from .candidate import CandidateSkill, propose_candidate
from .detector import PatternDetector, ToolPattern
from .gate import HeldOutEval, HeldOutResult, eval_candidate
from .promote import PromoteOutcome, promote_candidate

__all__ = [
    "CandidateSkill",
    "HeldOutEval",
    "HeldOutResult",
    "PatternDetector",
    "PromoteOutcome",
    "ToolPattern",
    "eval_candidate",
    "promote_candidate",
    "propose_candidate",
]
