"""Polaris domain shells — block 11.

A *domain shell* is a small bundle that customises the runtime for one
research discipline:

- **Evidence kinds** the wiki + provenance ledger should accept.
- **Citation parsers** for that field's identifier conventions
  (arxiv id, PubMed id, OpenReview id, ASME proceedings, etc).
- **Ethics gates** specific to the discipline (PII / consent / dual-use).
- **Eval rubric overlays** added to the baseline `polaris_evals` checks.

Public API:

    from polaris_domains import (
        DomainShell,
        EvidenceSpec,
        CitationStyle,
        EthicsGate,
        ml,
    )

Phase 2 ships the base ABC + the ``ml`` shell. P6 ships ``biomed``,
``math``, ``physics``, ``social``, and ``eng``.
"""
from __future__ import annotations

__version__ = "0.1.0"

from . import biomed, eng, math, ml, physics, social
from .base import (
    CitationParseError,
    CitationStyle,
    DomainShell,
    EthicsGate,
    EthicsVerdict,
    EvidenceSpec,
    ShellRegistry,
)


def default_registry() -> ShellRegistry:
    """Build a registry pre-populated with every built-in shell."""
    reg = ShellRegistry()
    reg.register(ml.ML_SHELL)
    reg.register(biomed.BIOMED_SHELL)
    reg.register(math.MATH_SHELL)
    reg.register(physics.PHYSICS_SHELL)
    reg.register(social.SOCIAL_SHELL)
    reg.register(eng.ENG_SHELL)
    return reg


__all__ = [
    "CitationParseError",
    "CitationStyle",
    "DomainShell",
    "EthicsGate",
    "EthicsVerdict",
    "EvidenceSpec",
    "ShellRegistry",
    "__version__",
    "biomed",
    "default_registry",
    "eng",
    "math",
    "ml",
    "physics",
    "social",
]
