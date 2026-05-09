"""Workflow-registry adapter tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_skills.workflow_registry import (
    build_default_registry,
    default,
    make_lit_survey_handler,
    make_pre_research_handlers,
    _corpus_from_args,
    _models_from_args,
    _scripted_from_args,
)


# ---------------------------------------------------------------------------
# Default registry
# ---------------------------------------------------------------------------


def test_default_registry_exposes_expected_keys() -> None:
    assert set(default.keys()) >= {
        "lit_survey", "pre_research_triage", "pre_research_init",
    }
    for handler in default.values():
        assert callable(handler)


def test_build_default_registry_returns_fresh_dict() -> None:
    a = build_default_registry()
    b = build_default_registry()
    assert a is not b
    assert a.keys() == b.keys()


# ---------------------------------------------------------------------------
# Argument parsing helpers
# ---------------------------------------------------------------------------


def test_scripted_from_args_handles_empty() -> None:
    assert _scripted_from_args({}) == []
    assert _scripted_from_args({"scripted_responses": []}) == []


def test_scripted_from_args_parses_text_and_tool_calls() -> None:
    out = _scripted_from_args(
        {
            "scripted_responses": [
                {"text": "hello"},
                {
                    "text": "calling",
                    "finish_reason": "tool_use",
                    "tool_calls": [
                        {"id": "t-1", "name": "search", "arguments": {"q": "x"}},
                    ],
                },
            ]
        }
    )
    assert len(out) == 2
    assert out[0].text == "hello"
    assert out[0].finish_reason == "stop"
    assert out[0].tool_calls == ()
    assert out[1].text == "calling"
    assert out[1].finish_reason == "tool_use"
    assert len(out[1].tool_calls) == 1
    assert out[1].tool_calls[0].name == "search"
    assert out[1].tool_calls[0].arguments == {"q": "x"}


def test_corpus_from_args_returns_none_when_absent() -> None:
    assert _corpus_from_args({}) is None
    assert _corpus_from_args({"corpus": []}) is None


def test_corpus_from_args_builds_indexed_corpus() -> None:
    corpus = _corpus_from_args(
        {
            "corpus": [
                {
                    "id": "p-1",
                    "title": "Hello",
                    "body": "Body",
                    "terms": ["greet", "demo"],
                },
            ]
        }
    )
    assert corpus is not None
    assert "p-1" in corpus.papers
    assert "p-1" in corpus.index["greet"]
    assert "p-1" in corpus.index["demo"]


def test_models_from_args_default_returns_workable_pair() -> None:
    pair = _models_from_args({})
    assert pair is not None
    # No reviewer specified → executor-only.
    assert pair.has_reviewer() is False


def test_models_from_args_with_reviewer() -> None:
    pair = _models_from_args(
        {
            "scripted_responses": [{"text": "exec"}],
            "reviewer_responses": [{"text": "review"}],
        }
    )
    assert pair.has_reviewer() is True


# ---------------------------------------------------------------------------
# Handler error paths
# ---------------------------------------------------------------------------


def test_lit_survey_handler_returns_error_on_missing_question(tmp_path: Path) -> None:
    handler = make_lit_survey_handler()
    out = handler(tmp_path, {})
    assert out.startswith("lit_survey:error:")
    assert "question" in out


def test_pre_research_handlers_error_on_missing_idea(tmp_path: Path) -> None:
    handlers = make_pre_research_handlers()
    triage_out = handlers["pre_research_triage"](tmp_path, {})
    init_out = handlers["pre_research_init"](tmp_path, {})
    assert triage_out.startswith("pre_research_triage:error:")
    assert init_out.startswith("pre_research_init:error:")


def test_pre_research_handlers_use_idea_when_provided(tmp_path: Path) -> None:
    """Smoke — handler accepts ``idea`` and fails for downstream reasons,
    not for missing-idea reasons. (Driving the workflow to completion
    would require a full scripted-response sequence; out of scope here.)"""
    handlers = make_pre_research_handlers()
    out = handlers["pre_research_triage"](
        tmp_path,
        {"idea": "explore X", "scripted_responses": [{"text": "ok"}]},
    )
    # Either succeeds (verdict in output) or fails downstream — but NOT for
    # "missing idea".
    assert "missing" not in out


# ---------------------------------------------------------------------------
# Registry loadable via the daemon CLI flag shape
# ---------------------------------------------------------------------------


def test_registry_loadable_via_module_attr_spec() -> None:
    """The polaris-daemon CLI loads the registry via importlib —
    ``--workflows polaris_skills.workflow_registry:default``. Verify
    the spec resolves correctly."""
    import importlib

    module = importlib.import_module("polaris_skills.workflow_registry")
    registry = getattr(module, "default")
    assert isinstance(registry, dict)
    assert "lit_survey" in registry
