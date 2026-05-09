"""The cross-model adversarial pair (ADR-002, block 02).

A ``CrossModelPair`` bundles an executor and an optional reviewer model.
At construction time it enforces the invariant that the two have
different ``FamilyTag`` values. Bypass requires the explicit
``allow_self_review`` flag, which itself is gated in daemon mode by
upstream policy.

The invariant lives at the runtime layer (this module) so every code path
that builds a pair gets it for free — there is no "I forgot to check"
case.
"""
from __future__ import annotations

from dataclasses import dataclass

from .base import FamilyTag, Model


class CrossModelInvariantError(RuntimeError):
    """Raised when an executor + reviewer pair share a family.

    The error message names both family tags and both model ids so an
    operator can see the conflict at a glance in logs.
    """


@dataclass
class CrossModelPair:
    """Executor model plus an optional cross-family reviewer model."""

    executor: Model
    reviewer: Model | None = None
    allow_self_review: bool = False

    def __post_init__(self) -> None:
        if self.reviewer is None:
            return
        if self.allow_self_review:
            return
        exec_family: FamilyTag = self.executor.family
        rev_family: FamilyTag = self.reviewer.family
        if exec_family == rev_family:
            raise CrossModelInvariantError(
                "Cross-model pair invariant violated: executor "
                f"{self.executor.model_id!r} (family={exec_family.value}) "
                "and reviewer "
                f"{self.reviewer.model_id!r} (family={rev_family.value}) "
                "share a family. Pass allow_self_review=True only if "
                "you have already weighed the risk; daemon mode rejects "
                "self-review by default."
            )

    def has_reviewer(self) -> bool:
        return self.reviewer is not None


__all__ = ["CrossModelInvariantError", "CrossModelPair"]
