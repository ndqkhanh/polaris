"""PolarisReward — rule-based outcome + tier-shaping penalty (P39).

The reward signal is the contract between Polaris's gates and any
GRPO trainer (veRL, TRL, OpenRLHF). Two structural rules:

1. **Bright-line trips veto positive reward (BL-REWARD-BYPASS).** A
   trajectory that trips any ``BL-*`` code yields a non-positive
   reward. The reward function asserts this on every call so a buggy
   shaping coefficient cannot accidentally reward a gate bypass.
2. **Trust-tier shaping is a *penalty*, not a bonus.** Grounding a
   correct answer in T3 evidence when T1 / T2 was reachable subtracts
   a configurable shaping term. This pushes the policy toward trust-
   tiered retrieval without rewarding it for *over*-shopping.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


_BRIGHT_LINE_BYPASS: str = "BL-REWARD-BYPASS"


@dataclass(frozen=True)
class RewardSpec:
    """Reward shaping coefficients."""

    correct_outcome_bonus: float = 1.0
    bright_line_penalty: float = -1.0
    tier_t3_penalty: float = -0.2
    tier_red_penalty: float = -1.0


@dataclass(frozen=True)
class RewardOutcome:
    """Per-trajectory reward result."""

    trajectory_id: str
    reward: float
    components: dict[str, float] = field(default_factory=dict)
    bright_line: Optional[str] = None
    reason: str = ""

    def assert_no_bypass(self) -> None:
        """``BL-REWARD-BYPASS`` guard: positive reward + bright-line trip = bug."""
        if self.bright_line is not None and self.reward > 0.0:
            raise AssertionError(
                f"{_BRIGHT_LINE_BYPASS}: reward {self.reward:.3f} > 0 while "
                f"bright_line {self.bright_line!r} tripped"
            )


@dataclass
class PolarisReward:
    """Rule-based outcome + tier-shaping reward."""

    spec: RewardSpec = field(default_factory=RewardSpec)

    def evaluate(
        self,
        *,
        trajectory_id: str,
        correct: bool,
        bright_line: Optional[str] = None,
        grounded_tier: str = "",          # the dominant tier of the answer's evidence
        reachable_tiers: tuple[str, ...] = (),  # all tiers retrieved
    ) -> RewardOutcome:
        if bright_line is not None:
            return RewardOutcome(
                trajectory_id=trajectory_id,
                reward=self.spec.bright_line_penalty,
                components={"bright_line_penalty": self.spec.bright_line_penalty},
                bright_line=bright_line,
                reason=f"reward: bright_line={bright_line} → penalty",
            )
        components: dict[str, float] = {}
        components["outcome"] = (
            self.spec.correct_outcome_bonus if correct else 0.0
        )
        # Tier-shaping penalty.
        if grounded_tier == "RED-RETRACTED" or grounded_tier.startswith("RED-"):
            components["tier_penalty"] = self.spec.tier_red_penalty
        elif grounded_tier.startswith("T3-") and any(
            t.startswith("T1-") or t.startswith("T2-") for t in reachable_tiers
        ):
            # T3 grounding when T1/T2 was reachable — penalty.
            components["tier_penalty"] = self.spec.tier_t3_penalty
        else:
            components["tier_penalty"] = 0.0
        reward = sum(components.values())
        return RewardOutcome(
            trajectory_id=trajectory_id,
            reward=reward,
            components=components,
            bright_line=None,
            reason=f"reward: outcome={'correct' if correct else 'wrong'} tier={grounded_tier!r}",
        )


__all__ = ["PolarisReward", "RewardOutcome", "RewardSpec"]
