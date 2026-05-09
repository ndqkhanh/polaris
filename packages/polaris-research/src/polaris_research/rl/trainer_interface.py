"""TrainerInterface — protocol every GRPO trainer must satisfy (P39)."""
from __future__ import annotations

from typing import Protocol

from .mask import RetrievedTokenMask
from .reward import RewardOutcome


class TrainerInterface(Protocol):
    """Trainer-agnostic interface.

    Polaris does not ship a trainer; it ships the *contract* between
    a trainer (veRL / TRL / OpenRLHF) and Polaris's reward + mask
    primitives. Implementers only have to satisfy four methods.
    """

    def step(
        self,
        *,
        rollout_id: str,
        token_ids: tuple[int, ...],
        mask: RetrievedTokenMask,
        reward: RewardOutcome,
    ) -> None:
        """Apply one GRPO update for the given rollout."""
        ...

    def save(self, path: str) -> None:
        """Save current policy weights."""
        ...

    def load(self, path: str) -> None:
        """Load policy weights."""
        ...

    @property
    def step_count(self) -> int:
        """Total GRPO updates applied so far."""
        ...


__all__ = ["TrainerInterface"]
