"""RL recipe primitives — reward fn, token mask, trainer interface (P39)."""
from __future__ import annotations

from .mask import RetrievedTokenMask
from .reward import PolarisReward, RewardOutcome, RewardSpec
from .trainer_interface import TrainerInterface

__all__ = [
    "PolarisReward",
    "RetrievedTokenMask",
    "RewardOutcome",
    "RewardSpec",
    "TrainerInterface",
]
