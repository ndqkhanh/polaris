"""Orchestration primitives — Tournament + Elo over hypotheses (v2.2 P32).

[Towards an AI Co-Scientist (arXiv 2502.18864)](https://arxiv.org/abs/2502.18864)
shows that hypothesis quality scales with test-time compute when
generation is structured as Generate → Debate → Tournament-Evolve over
a *population* with Elo ranking. This package generalises Polaris's
existing cross-family adversarial *pair* into a *population*: every
candidate hypothesis enters a pool, pairs are scheduled by proximity,
the cross-family debate decides each pairing, and Elo updates rank the
field.

Public API::

    from polaris_core.orchestration import (
        Hypothesis, HypothesisPool, Tournament,
        Debate, DebateResult,
        propose_mutations, schedule_neighbours,
        MetaReview, GateThreshold,
    )

Bright-lines surfaced from this module:

* ``BL-TOURNAMENT-PROMOTE`` — graduation past a program's
  ``GateThreshold`` requires HITL.
* ``BL-TOURNAMENT-COST`` — debate scheduler honours the program's
  cost envelope.
"""
from __future__ import annotations

from .debate import CrossFamilyInvariantError, Debate, DebateResult
from .elo import EloEntry, EloLedger, expected_score, k_factor_default, update_elo
from .evolution import MutationKind, propose_mutations
from .meta_review import GateThreshold, MetaReview, evaluate_threshold
from .proximity import schedule_neighbours
from .tournament import Hypothesis, HypothesisPool, Tournament

__all__ = [
    "CrossFamilyInvariantError",
    "Debate",
    "DebateResult",
    "EloEntry",
    "EloLedger",
    "GateThreshold",
    "Hypothesis",
    "HypothesisPool",
    "MetaReview",
    "MutationKind",
    "Tournament",
    "evaluate_threshold",
    "expected_score",
    "k_factor_default",
    "propose_mutations",
    "schedule_neighbours",
    "update_elo",
]
