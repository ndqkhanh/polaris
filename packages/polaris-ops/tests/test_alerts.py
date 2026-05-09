"""Phase 7c: budget alert tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_core.observability import CostEntry, CostLedger
from polaris_core.permissions import (
    ActionKind,
    PermissionBridge,
    PermissionMode,
)
from polaris_ops import BudgetCap, check_budget


def _seed(events_dir: Path, total_usd: float) -> None:
    events_dir.mkdir(parents=True, exist_ok=True)
    led = CostLedger(events_dir)
    led.append(
        CostEntry(
            ts=1.0, model_id="m", family="anthropic",
            tier="fast", tokens_in=10, tokens_out=10, cost_usd=total_usd,
        )
    )


def test_alert_below_threshold_returns_no_decision(tmp_path: Path) -> None:
    events = tmp_path / ".polaris" / "events"
    _seed(events, total_usd=0.05)
    alert = check_budget(events, BudgetCap(total_usd=1.0))
    assert not alert.threshold_hit
    assert not alert.over_cap
    assert alert.bridge_decision is None
    assert alert.fraction_consumed == pytest.approx(0.05)


def test_alert_over_cap_calls_bridge(tmp_path: Path) -> None:
    events = tmp_path / ".polaris" / "events"
    _seed(events, total_usd=2.0)
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    alert = check_budget(
        events, BudgetCap(total_usd=1.0), bridge=bridge
    )
    assert alert.over_cap
    assert alert.bridge_decision is not None
    assert alert.bridge_decision.is_bright_line
    assert alert.bridge_decision.bright_line is not None
    assert alert.bridge_decision.bright_line.code == "BL-SPEND-OVER"
    assert (
        alert.bridge_decision.action.kind is ActionKind.BUDGET_OVER
    )


def test_alert_over_cap_without_bridge_skips_decision(tmp_path: Path) -> None:
    events = tmp_path / ".polaris" / "events"
    _seed(events, total_usd=2.0)
    alert = check_budget(events, BudgetCap(total_usd=1.0))
    assert alert.over_cap
    assert alert.bridge_decision is None


def test_alert_threshold_hit_without_overflow(tmp_path: Path) -> None:
    events = tmp_path / ".polaris" / "events"
    _seed(events, total_usd=0.85)
    alert = check_budget(events, BudgetCap(total_usd=1.0, warn_at_pct=0.8))
    assert alert.threshold_hit
    assert not alert.over_cap
