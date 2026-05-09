"""Phase 1e: mode taxonomy + auto-router tests."""
from __future__ import annotations

import pytest

from polaris_cli.modes import (
    DEFAULT_MODE,
    LEGACY_ALIASES,
    AraMode,
    classify_for_auto_mode,
    parse_mode,
    permission_mode_for,
    system_prompt_for,
)
from polaris_core.permissions import PermissionMode


def test_mode_taxonomy_is_exactly_four() -> None:
    assert tuple(m.value for m in AraMode) == (
        "edit_automatically",
        "ask_before_edits",
        "plan_mode",
        "auto_mode",
    )


def test_default_mode_is_edit_automatically() -> None:
    assert DEFAULT_MODE is AraMode.EDIT_AUTOMATICALLY


def test_legacy_aliases_starts_empty() -> None:
    # Polaris is fresh; legacy alias map should be empty until v2.
    assert LEGACY_ALIASES == {}


def test_parse_mode_accepts_canonical_names() -> None:
    assert parse_mode("edit_automatically") is AraMode.EDIT_AUTOMATICALLY
    assert parse_mode("ask_before_edits") is AraMode.ASK_BEFORE_EDITS
    assert parse_mode("plan_mode") is AraMode.PLAN_MODE
    assert parse_mode("auto_mode") is AraMode.AUTO_MODE


def test_parse_mode_strips_and_lowercases() -> None:
    assert parse_mode("  Plan_Mode  ") is AraMode.PLAN_MODE


def test_parse_mode_rejects_unknown() -> None:
    with pytest.raises(ValueError) as exc:
        parse_mode("agent")
    assert "unknown mode" in str(exc.value).lower()


def test_system_prompt_for_each_mode_is_distinct() -> None:
    prompts = [system_prompt_for(m) for m in AraMode]
    assert len(set(prompts)) == 4
    assert all("polaris" in p.lower() for p in prompts)


def test_permission_mode_mapping() -> None:
    assert permission_mode_for(AraMode.EDIT_AUTOMATICALLY) is PermissionMode.NORMAL
    assert permission_mode_for(AraMode.ASK_BEFORE_EDITS) is PermissionMode.STRICT
    assert permission_mode_for(AraMode.PLAN_MODE) is PermissionMode.NORMAL


# --- auto_mode router ---


def test_router_default_for_empty_prompt_is_plan() -> None:
    target, reason = classify_for_auto_mode("")
    assert target is AraMode.PLAN_MODE
    assert "empty" in reason


def test_router_planning_verbs_route_to_plan() -> None:
    for prompt in [
        "Outline a study on retrieval augmented generation",
        "Sketch a plan for the next two weeks",
        "Propose three follow-up experiments",
        "Design the evaluation rubric",
    ]:
        target, _ = classify_for_auto_mode(prompt)
        assert target is AraMode.PLAN_MODE, prompt


def test_router_dangerous_verbs_route_to_strict() -> None:
    for prompt in [
        "Publish the preprint to arxiv tonight",
        "Delete the old eval runs",
        "Push the code to the public repo",
        "Email the sponsor with the latest numbers",
    ]:
        target, _ = classify_for_auto_mode(prompt)
        assert target is AraMode.ASK_BEFORE_EDITS, prompt


def test_router_read_verbs_route_to_plan() -> None:
    for prompt in [
        "Survey recent papers on diffusion models",
        "Analyse the failure modes",
        "Compare ResNet-50 and ViT-Base on CIFAR-10",
    ]:
        target, _ = classify_for_auto_mode(prompt)
        assert target is AraMode.PLAN_MODE, prompt


def test_router_execute_verbs_route_to_edit() -> None:
    for prompt in [
        "Train a small ResNet on CIFAR-10",
        "Implement the training loop",
        "Run the eval suite",
        "Refactor the data loader",
    ]:
        target, _ = classify_for_auto_mode(prompt)
        assert target is AraMode.EDIT_AUTOMATICALLY, prompt


def test_router_unknown_prompt_defaults_to_plan() -> None:
    target, reason = classify_for_auto_mode("blarg foo bar")
    assert target is AraMode.PLAN_MODE
    assert "no-rule" in reason
