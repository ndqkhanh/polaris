"""Polaris RL recipe scaffold (v2.4 P39).

[Search-R1 (arXiv 2503.09516)](https://arxiv.org/abs/2503.09516) trains
a small LLM on PPO/GRPO with retrieved-token masking and outcome-only
reward; Tongyi DeepResearch's GRPO setup uses the same recipe shape.

This package ships the *contract* — the reward function, the
retrieved-token mask spec, and a trainer-agnostic interface. Actual
training runs are operator-driven and live outside the codebase.
"""
from __future__ import annotations

__version__ = "0.1.0"

from .rl import (
    PolarisReward,
    RetrievedTokenMask,
    RewardOutcome,
    RewardSpec,
    TrainerInterface,
)

__all__ = [
    "PolarisReward",
    "RetrievedTokenMask",
    "RewardOutcome",
    "RewardSpec",
    "TrainerInterface",
    "__version__",
]
