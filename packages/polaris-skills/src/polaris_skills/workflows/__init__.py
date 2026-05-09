"""End-to-end orchestrators built on the Polaris runtime.

Each workflow is a function ``run(...)`` that wires up a session-scoped
runtime (loop, bridge, hooks, memory) and drives the agent loop through
a complete research artefact (lit survey, experiment, paper draft, etc).

Phase 1f ships ``lit_survey.run``. P2-P5 add experiment, writing, and
publication workflows.
"""
from __future__ import annotations

from . import lit_survey

__all__ = ["lit_survey"]
