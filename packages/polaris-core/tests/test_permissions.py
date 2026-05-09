"""Phase 1c: Permission Bridge + bright-line tests."""
from __future__ import annotations

import pytest

from polaris_core.permissions import (
    BRIGHT_LINES,
    ActionKind,
    BrightLine,
    PermissionBridge,
    PermissionMode,
    PermissionVerdict,
    ResearchAction,
)
from polaris_core.permissions.bright_lines import find_bright_line


def _action(kind: ActionKind, **md) -> ResearchAction:
    return ResearchAction(kind=kind, summary=f"do {kind.value}", target="x", metadata=md)


def test_bright_lines_has_at_least_seven_entries() -> None:
    assert len(BRIGHT_LINES) >= 7


def test_every_bright_line_has_unique_code_and_unique_kind() -> None:
    codes = [bl.code for bl in BRIGHT_LINES]
    kinds = [bl.action_kind for bl in BRIGHT_LINES]
    assert len(codes) == len(set(codes))
    assert len(kinds) == len(set(kinds))


@pytest.mark.parametrize("bl", BRIGHT_LINES, ids=lambda bl: bl.code)
def test_bright_line_always_escalates_in_normal_mode(bl: BrightLine) -> None:
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    decision = bridge.decide(_action(bl.action_kind))
    assert decision.verdict is PermissionVerdict.ASK
    assert decision.is_bright_line
    assert decision.bright_line is not None
    assert decision.bright_line.code == bl.code
    assert decision.escalation is not None


@pytest.mark.parametrize("bl", BRIGHT_LINES, ids=lambda bl: bl.code)
def test_bright_line_always_escalates_even_in_yolo(bl: BrightLine) -> None:
    bridge = PermissionBridge(mode=PermissionMode.YOLO)
    decision = bridge.decide(_action(bl.action_kind))
    assert decision.verdict is PermissionVerdict.ASK


def test_normal_mode_allows_scratch_and_get(tmp_path) -> None:
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    for kind in (
        ActionKind.FS_WRITE_SCRATCH,
        ActionKind.NET_GET,
        ActionKind.COMPUTE_LOCAL,
        ActionKind.COMM_DRAFT,
    ):
        d = bridge.decide(_action(kind))
        assert d.verdict is PermissionVerdict.ALLOW, kind.value


def test_always_deny_kind_returns_deny_in_every_mode() -> None:
    for mode in PermissionMode:
        bridge = PermissionBridge(mode=mode)
        d = bridge.decide(_action(ActionKind.FS_WRITE_OUTSIDE))
        assert d.verdict is PermissionVerdict.DENY


def test_normal_mode_allows_program_writes_without_asking() -> None:
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    d = bridge.decide(_action(ActionKind.FS_WRITE_PROGRAM))
    assert d.verdict is PermissionVerdict.ALLOW


def test_strict_mode_asks_for_program_writes() -> None:
    bridge = PermissionBridge(mode=PermissionMode.STRICT)
    d = bridge.decide(_action(ActionKind.FS_WRITE_PROGRAM))
    assert d.verdict is PermissionVerdict.ASK


def test_yolo_mode_allows_paid_api_but_not_bright_line() -> None:
    bridge = PermissionBridge(mode=PermissionMode.YOLO)
    paid = bridge.decide(_action(ActionKind.NET_PAID_API))
    assert paid.verdict is PermissionVerdict.ALLOW
    bright = bridge.decide(_action(ActionKind.PUBLISH_PREPRINT))
    assert bright.verdict is PermissionVerdict.ASK


def test_strict_mode_asks_for_paid_api() -> None:
    bridge = PermissionBridge(mode=PermissionMode.STRICT)
    d = bridge.decide(_action(ActionKind.NET_PAID_API))
    assert d.verdict is PermissionVerdict.ASK


def test_find_bright_line_returns_none_for_safe_kinds() -> None:
    assert find_bright_line(ActionKind.NET_GET) is None
    assert find_bright_line(ActionKind.COMPUTE_LOCAL) is None


def test_decision_carries_escalation_metadata_for_humans() -> None:
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    action = _action(ActionKind.PUBLISH_PREPRINT, venue="arxiv", title="T")
    d = bridge.decide(action)
    assert d.escalation is not None
    assert d.escalation.metadata["venue"] == "arxiv"
    assert d.escalation.bright_line_code == "BL-PUBLISH-PREPRINT"


def test_pre_approved_bright_line_promotes_to_allow() -> None:
    """HITL-approved bright lines become ALLOW but still emit an escalation."""
    bridge = PermissionBridge(
        mode=PermissionMode.NORMAL,
        pre_approved_kinds=frozenset({ActionKind.PUBLISH_PREPRINT}),
    )
    d = bridge.decide(_action(ActionKind.PUBLISH_PREPRINT))
    assert d.verdict is PermissionVerdict.ALLOW
    assert d.is_bright_line
    assert d.escalation is not None
    assert "HITL pre-approved" in d.reason


def test_pre_approved_always_deny_kind_promotes_to_allow() -> None:
    """HITL pre-approval can override even an always-deny kind."""
    bridge = PermissionBridge(
        mode=PermissionMode.NORMAL,
        pre_approved_kinds=frozenset({ActionKind.FS_WRITE_OUTSIDE}),
    )
    d = bridge.decide(_action(ActionKind.FS_WRITE_OUTSIDE))
    assert d.verdict is PermissionVerdict.ALLOW
    assert "HITL pre-approved" in d.reason


def test_pre_approved_unrelated_kind_does_not_affect_others() -> None:
    bridge = PermissionBridge(
        mode=PermissionMode.NORMAL,
        pre_approved_kinds=frozenset({ActionKind.PUBLISH_PREPRINT}),
    )
    d = bridge.decide(_action(ActionKind.PUBLISH_VENUE))
    assert d.verdict is PermissionVerdict.ASK
    assert d.is_bright_line
