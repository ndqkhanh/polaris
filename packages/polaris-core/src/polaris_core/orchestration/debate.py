"""Pairwise Debate primitive — preserves cross-family invariant (P32).

Each Debate accepts two ``Hypothesis`` candidates and a *judge* whose
family **must** differ from the family that produced either candidate.
ADR-002's cross-family invariant carries into the tournament: the
debate is the same adversarial-pair check, lifted to a pairing.

The default :class:`Debate` is a structural, deterministic baseline:
the candidate with more evidence rows wins; ties are broken by claim
length parity (shorter claim, more focused, wins). Real
implementations override ``_decide`` with an LLM-as-judge call.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from ._types import Hypothesis


# `from __future__ import annotations` keeps every annotation a string
# at runtime, so we never need a concrete import of `Hypothesis` here —
# breaking the tournament ↔ debate cycle.
class CrossFamilyInvariantError(RuntimeError):
    """Raised when a Debate's judge shares a family with a candidate."""


@dataclass(frozen=True)
class DebateResult:
    """Outcome of one Debate."""

    debate_id: str
    a: "Hypothesis"
    b: "Hypothesis"
    score_a: float                  # 1.0 win / 0.5 draw / 0.0 loss
    judge_family: str
    rationale: str = ""


@dataclass
class Debate:
    """Pairwise judge respecting the cross-family invariant.

    ``family_lookup`` maps a hypothesis's id to the model family that
    produced it. The Debate refuses to score a pairing where either
    candidate's family equals ``judge_family``.
    """

    judge_family: str
    family_lookup: Callable[[str], str]

    def evaluate(self, a: "Hypothesis", b: "Hypothesis") -> DebateResult:
        a_fam = self.family_lookup(a.hypothesis_id)
        b_fam = self.family_lookup(b.hypothesis_id)
        if a_fam == self.judge_family or b_fam == self.judge_family:
            raise CrossFamilyInvariantError(
                f"Debate refused: judge_family={self.judge_family!r} matches "
                f"a candidate (a_fam={a_fam!r}, b_fam={b_fam!r})"
            )
        score_a, rationale = self._decide(a, b)
        return DebateResult(
            debate_id=f"debate:{a.hypothesis_id}:{b.hypothesis_id}",
            a=a, b=b,
            score_a=score_a,
            judge_family=self.judge_family,
            rationale=rationale,
        )

    # --- subclass hooks ------------------------------------------------

    def _decide(self, a: "Hypothesis", b: "Hypothesis") -> tuple[float, str]:
        """Default: more-evidence wins; ties → shorter-claim wins; full tie → draw."""
        ev_a = len(a.evidence_ids)
        ev_b = len(b.evidence_ids)
        if ev_a > ev_b:
            return 1.0, f"a evidence={ev_a} > b evidence={ev_b}"
        if ev_b > ev_a:
            return 0.0, f"b evidence={ev_b} > a evidence={ev_a}"
        len_a = len(a.claim or "")
        len_b = len(b.claim or "")
        if len_a < len_b and len_a > 0:
            return 1.0, "tie on evidence; a shorter claim wins"
        if len_b < len_a and len_b > 0:
            return 0.0, "tie on evidence; b shorter claim wins"
        return 0.5, "full tie"


__all__ = ["CrossFamilyInvariantError", "Debate", "DebateResult"]
