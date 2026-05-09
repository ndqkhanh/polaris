"""Registry adapter — bridges polaris-skills workflows to the daemon CLI.

The Polaris daemon (``polaris-daemon/cli.py``) accepts a workflow registry
of shape ``dict[str, Callable[[Path, dict], str]]`` via the
``--workflows polaris_skills.workflow_registry:default`` flag. Each
polaris-skills workflow has its own native signature
(``lit_survey.run(question, program_dir, *, models, ...)`` etc.), so this
module provides shape-adapters that:

1. Parse required parameters from the task ``arguments`` dict.
2. Construct ``CrossModelPair`` from scripted responses provided by the
   task (so dev / soak / CI runs work without a real LLM).
3. Invoke the underlying ``run(...)`` function.
4. Return a one-line status string.

Production deployments override ``default`` by composing their own
registry from these shape-adapters with real model factories. Example::

    from polaris_skills.workflow_registry import (
        make_lit_survey_handler, make_pre_research_handlers,
    )

    def my_models_factory():
        return CrossModelPair(executor=AnthropicModel(...), reviewer=...)

    registry = {
        "lit_survey": make_lit_survey_handler(my_models_factory),
        **make_pre_research_handlers(my_models_factory),
    }

The ``default`` registry uses ``MockExecutor`` driven by
``arguments["scripted_responses"]`` so the daemon CLI works end-to-end
without any extra wiring.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Iterable

from polaris_core.models import (
    CrossModelPair,
    MockExecutor,
    MockReviewer,
    ScriptedResponse,
    ToolCallRequest,
)

from .builtin.research_lit.tools import LiteratureCorpus, CorpusPaper
from .workflows import lit_survey
from .workflows import pre_research


WorkflowFn = Callable[[Path, dict], str]


# ---------------------------------------------------------------------------
# Argument parsing helpers
# ---------------------------------------------------------------------------


def _scripted_from_args(args: dict) -> list[ScriptedResponse]:
    """Build a list of :class:`ScriptedResponse` from the task arguments.

    Each entry in ``args["scripted_responses"]`` is a dict with shape::

        {"text": "...",
         "finish_reason": "stop" | "tool_use",
         "tool_calls": [{"id": "...", "name": "...", "arguments": {...}}]}

    Missing fields default to a plain text response that ends the turn.
    """
    raw = args.get("scripted_responses") or []
    out: list[ScriptedResponse] = []
    for entry in raw:
        tool_calls = tuple(
            ToolCallRequest(
                id=tc.get("id", f"call-{i}"),
                name=tc["name"],
                arguments=dict(tc.get("arguments", {})),
            )
            for i, tc in enumerate(entry.get("tool_calls", []))
        )
        out.append(
            ScriptedResponse(
                text=entry.get("text", ""),
                tool_calls=tool_calls,
                finish_reason=entry.get("finish_reason", "stop"),
            )
        )
    return out


def _models_from_args(args: dict, *, allow_self_review: bool = True) -> CrossModelPair:
    """Build a CrossModelPair from scripted-response args (dev / CI path).

    Production handlers compose their own factories that return real
    Anthropic / OpenAI / Bedrock models — see module docstring.
    """
    script = _scripted_from_args(args)
    executor = MockExecutor(script=script or [ScriptedResponse(text="ok")])
    reviewer_script = args.get("reviewer_responses")
    reviewer = (
        MockReviewer(script=_scripted_from_args({"scripted_responses": reviewer_script}))
        if reviewer_script
        else None
    )
    return CrossModelPair(
        executor=executor,
        reviewer=reviewer,
        allow_self_review=allow_self_review,
    )


def _corpus_from_args(args: dict) -> LiteratureCorpus | None:
    """Build a LiteratureCorpus from ``args['corpus']``.

    Each entry is ``{"id", "title", "body", "terms": [...]}``.
    """
    raw = args.get("corpus")
    if not raw:
        return None
    corpus = LiteratureCorpus()
    for entry in raw:
        corpus.add(
            CorpusPaper(
                paper_id=entry["id"],
                title=entry.get("title", ""),
                body=entry.get("body", ""),
            ),
            terms=tuple(entry.get("terms", [])),
        )
    return corpus


# ---------------------------------------------------------------------------
# Shape-adapters
# ---------------------------------------------------------------------------


def make_lit_survey_handler(
    models_factory: Callable[[dict], CrossModelPair] | None = None,
) -> WorkflowFn:
    """Adapter for :func:`polaris_skills.workflows.lit_survey.run`.

    Required task arguments:
    * ``question`` — the research question.

    Optional task arguments:
    * ``corpus`` — list of papers (see :func:`_corpus_from_args`).
    * ``scripted_responses`` — drives the MockExecutor when no factory.
    * ``max_iterations`` — default 16.
    """

    def _handler(program_dir: Path, args: dict) -> str:
        question = args.get("question")
        if not question:
            return "lit_survey:error:missing question"
        models = (
            models_factory(args)
            if models_factory is not None
            else _models_from_args(args)
        )
        corpus = _corpus_from_args(args)
        try:
            result = lit_survey.run(
                question=question,
                program_dir=program_dir,
                models=models,
                corpus=corpus,
                max_iterations=int(args.get("max_iterations", 16)),
            )
        except Exception as exc:  # noqa: BLE001
            return f"lit_survey:error:{exc!r}"
        return f"lit_survey:ok:claims={len(result.claim_ids)}"

    return _handler


def make_pre_research_handlers(
    models_factory: Callable[[dict], CrossModelPair] | None = None,
) -> dict[str, WorkflowFn]:
    """Adapters for :func:`pre_research.run_triage` and ``run_init``."""

    def _models(args: dict) -> CrossModelPair:
        return (
            models_factory(args) if models_factory is not None else _models_from_args(args)
        )

    def _triage(program_dir: Path, args: dict) -> str:
        idea = args.get("idea") or args.get("instructions")
        if not idea:
            return "pre_research_triage:error:missing 'idea' or 'instructions'"
        instructions = (
            args.get("instructions")
            or f"Triage this idea adversarially: {idea}"
        )
        try:
            result = pre_research.run_triage(
                program_dir=program_dir,
                models=_models(args),
                instructions=instructions,
                max_iterations=int(args.get("max_iterations", 16)),
            )
        except Exception as exc:  # noqa: BLE001
            return f"pre_research_triage:error:{exc!r}"
        return f"pre_research_triage:ok:verdict={getattr(result, 'verdict', '?')}"

    def _init(program_dir: Path, args: dict) -> str:
        idea = args.get("idea") or args.get("instructions")
        if not idea:
            return "pre_research_init:error:missing 'idea' or 'instructions'"
        instructions = (
            args.get("instructions")
            or f"Initialise the program for: {idea}"
        )
        try:
            pre_research.run_init(
                program_dir=program_dir,
                models=_models(args),
                instructions=instructions,
                max_iterations=int(args.get("max_iterations", 16)),
            )
        except Exception as exc:  # noqa: BLE001
            return f"pre_research_init:error:{exc!r}"
        return "pre_research_init:ok"

    return {
        "pre_research_triage": _triage,
        "pre_research_init": _init,
    }


# ---------------------------------------------------------------------------
# Default registry
# ---------------------------------------------------------------------------


def build_default_registry() -> dict[str, WorkflowFn]:
    """Compose the default registry — uses MockExecutor + scripted args.

    Production deployments build their own registry from the same
    shape-adapters but with real model factories.
    """
    registry: dict[str, WorkflowFn] = {}
    registry["lit_survey"] = make_lit_survey_handler()
    registry.update(make_pre_research_handlers())
    return registry


default = build_default_registry()


__all__ = [
    "WorkflowFn",
    "build_default_registry",
    "default",
    "make_lit_survey_handler",
    "make_pre_research_handlers",
]
