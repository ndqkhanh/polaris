"""Phase 2: budget tracker tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_core.observability import CostEntry, CostLedger
from polaris_ops import BudgetCap, BudgetTracker


def _seed(tmp_path: Path) -> None:
    led = CostLedger(tmp_path)
    led.append(CostEntry(ts=1.0, model_id="a", family="anthropic", tier="fast", tokens_in=10, tokens_out=5, cost_usd=0.01))
    led.append(CostEntry(ts=2.0, model_id="b", family="openai", tier="smart", tokens_in=20, tokens_out=15, cost_usd=0.05))
    led.append(CostEntry(ts=3.0, model_id="a", family="anthropic", tier="fast", tokens_in=10, tokens_out=5, cost_usd=0.04))


def test_total_usd_sums_entries(tmp_path: Path) -> None:
    _seed(tmp_path)
    tr = BudgetTracker(tmp_path)
    assert tr.total_usd() == pytest.approx(0.10)


def test_remaining_and_fraction_consumed(tmp_path: Path) -> None:
    _seed(tmp_path)
    tr = BudgetTracker(tmp_path)
    cap = BudgetCap(total_usd=1.0, warn_at_pct=0.5)
    assert tr.remaining_usd(cap) == pytest.approx(0.9)
    assert tr.fraction_consumed(cap) == pytest.approx(0.10)
    assert tr.at_warn_threshold(cap) is False


def test_at_warn_threshold_when_over_pct(tmp_path: Path) -> None:
    _seed(tmp_path)
    tr = BudgetTracker(tmp_path)
    assert tr.at_warn_threshold(BudgetCap(total_usd=0.10, warn_at_pct=0.5)) is True


def test_would_exceed_predicts_overflow(tmp_path: Path) -> None:
    _seed(tmp_path)
    tr = BudgetTracker(tmp_path)
    cap = BudgetCap(total_usd=0.15)
    assert tr.would_exceed(0.04, cap) is False
    assert tr.would_exceed(0.10, cap) is True


def test_tier_breakdown(tmp_path: Path) -> None:
    _seed(tmp_path)
    tr = BudgetTracker(tmp_path)
    breakdown = tr.tier_breakdown()
    assert breakdown["fast"] == pytest.approx(0.05)
    assert breakdown["smart"] == pytest.approx(0.05)


def test_family_breakdown(tmp_path: Path) -> None:
    _seed(tmp_path)
    tr = BudgetTracker(tmp_path)
    breakdown = tr.family_breakdown()
    assert breakdown["anthropic"] == pytest.approx(0.05)
    assert breakdown["openai"] == pytest.approx(0.05)


def test_reload_picks_up_new_entries(tmp_path: Path) -> None:
    _seed(tmp_path)
    tr = BudgetTracker(tmp_path)
    led = CostLedger(tmp_path)
    led.append(CostEntry(ts=4.0, model_id="c", family="google", tier="fast", tokens_in=1, tokens_out=1, cost_usd=0.20))
    tr.reload()
    assert tr.total_usd() == pytest.approx(0.30)


def test_zero_cap_is_always_consumed(tmp_path: Path) -> None:
    _seed(tmp_path)
    tr = BudgetTracker(tmp_path)
    assert tr.fraction_consumed(BudgetCap(total_usd=0.0)) == 1.0
