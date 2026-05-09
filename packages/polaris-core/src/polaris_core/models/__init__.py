"""Polaris model providers — abstraction + cross-model pair invariant.

Public API:

    from polaris_core.models import (
        FamilyTag,
        Model,
        ModelResponse,
        Usage,
        MockExecutor,
        MockReviewer,
        CrossModelPair,
        CrossModelInvariantError,
    )

The cross-model pair invariant (ADR-002) is enforced in
``CrossModelPair.__init__``; same-family review raises
``CrossModelInvariantError`` unless ``allow_self_review`` is explicit.
"""
from __future__ import annotations

from .base import FamilyTag, Model, ModelResponse, ToolCallRequest, Usage
from .mock import MockExecutor, MockReviewer, ScriptedResponse
from .pair import CrossModelInvariantError, CrossModelPair

__all__ = [
    "CrossModelInvariantError",
    "CrossModelPair",
    "FamilyTag",
    "MockExecutor",
    "MockReviewer",
    "Model",
    "ModelResponse",
    "ScriptedResponse",
    "ToolCallRequest",
    "Usage",
]
