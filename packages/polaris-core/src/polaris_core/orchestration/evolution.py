"""Evolution agent — propose mutations of top-Elo hypotheses (P32)."""
from __future__ import annotations

import enum
from dataclasses import dataclass

from ._types import Hypothesis


class MutationKind(str, enum.Enum):
    """Three Co-Scientist-style mutation operators."""

    GENERALISE = "generalise"
    SPECIALISE = "specialise"
    CROSS_POLLINATE = "cross_pollinate"


def propose_mutations(
    parent: Hypothesis,
    *,
    kinds: tuple[MutationKind, ...] = (
        MutationKind.GENERALISE,
        MutationKind.SPECIALISE,
        MutationKind.CROSS_POLLINATE,
    ),
    neighbour: Hypothesis | None = None,
) -> list[Hypothesis]:
    """Return one child hypothesis per requested mutation kind.

    ``CROSS_POLLINATE`` requires a ``neighbour`` argument; if missing,
    the cross-pollinate kind is skipped silently. The parent's
    ``ancestor_id`` chain is preserved on every child.
    """
    out: list[Hypothesis] = []
    for kind in kinds:
        if kind is MutationKind.CROSS_POLLINATE and neighbour is None:
            continue
        child = _make_child(parent, kind=kind, neighbour=neighbour)
        out.append(child)
    return out


def _make_child(parent: Hypothesis, *, kind: MutationKind,
                neighbour: Hypothesis | None) -> Hypothesis:
    new_id = f"{parent.hypothesis_id}::{kind.value}"
    if kind is MutationKind.GENERALISE:
        new_claim = _generalise_claim(parent.claim)
    elif kind is MutationKind.SPECIALISE:
        new_claim = _specialise_claim(parent.claim)
    else:                                           # CROSS_POLLINATE
        new_claim = _cross_pollinate(parent.claim, (neighbour.claim if neighbour else ""))
    return Hypothesis(
        hypothesis_id=new_id,
        claim=new_claim,
        evidence_ids=parent.evidence_ids,
        generation=parent.generation + 1,
        ancestor_id=parent.hypothesis_id,
    )


def _generalise_claim(claim: str) -> str:
    return f"In general, {claim}".strip()


def _specialise_claim(claim: str) -> str:
    return f"Specifically, {claim}".strip()


def _cross_pollinate(a: str, b: str) -> str:
    if not b:
        return a
    return f"{a} — combined with: {b}"


__all__ = ["MutationKind", "propose_mutations"]
