"""ML shell instance.

Bundles the evidence kinds, citation parsers, and gate set for ML
research. Importing the module yields a ready-to-register ``ML_SHELL``
singleton; tests can also instantiate ``MLShell()`` directly.
"""
from __future__ import annotations

import re

from ..base import CitationStyle, DomainShell, EthicsGate, EvidenceSpec
from .gates import (
    CompetitiveFairComparisonGate,
    DatasetLeakageGate,
    DatasetLicenseGate,
    DatasetPIIGate,
)

_ARXIV_RE = re.compile(r"\b(?:arXiv:)?(\d{4}\.\d{4,5}(?:v\d+)?)\b", re.IGNORECASE)
_OPENREVIEW_RE = re.compile(
    r"\b((?=[A-Za-z0-9]*[A-Za-z])(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{8,})\b"
)
_HF_RE = re.compile(r"\b([\w.-]+/[\w.-]+)\b")
_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[\w./-]+)\b")


class MLShell(DomainShell):
    """Domain shell for machine learning research."""

    name = "ml"
    source_priority = (
        "openalex",
        "arxiv",
        "semantic_scholar",
        "crossref",
        "github",
        "huggingface",
    )

    @property
    def description(self) -> str:
        return "Machine learning research (datasets, models, experiments, ablations)"

    @property
    def evidence_specs(self) -> tuple[EvidenceSpec, ...]:
        return (
            EvidenceSpec(
                kind="dataset",
                description="A dataset used as input to or evaluation of a model.",
                locator_hint="hf://author/dataset OR sha256:...",
            ),
            EvidenceSpec(
                kind="model_run",
                description="One training or fine-tuning run with config + metrics.",
                locator_hint="lab_notebook:run-<id> or wandb://...",
            ),
            EvidenceSpec(
                kind="metric",
                description="One numeric measurement from an evaluation pass.",
                locator_hint="lab_notebook:run-<id>#metric-name",
            ),
            EvidenceSpec(
                kind="ablation",
                description="One row of an ablation table.",
                locator_hint="lab_notebook:ablation-<id>#row-<n>",
            ),
            EvidenceSpec(
                kind="paper",
                description="An ML paper (arXiv / OpenReview / venue) cited as prior art.",
                locator_hint="arXiv:1234.5678",
            ),
        )

    @property
    def citation_styles(self) -> tuple[CitationStyle, ...]:
        return (
            CitationStyle(
                name="arxiv",
                pattern=_ARXIV_RE,
                canonical_format="arXiv:1234.5678 (or 1234.5678v2)",
            ),
            CitationStyle(
                name="doi",
                pattern=_DOI_RE,
                canonical_format="10.xxxx/abcdef",
            ),
            CitationStyle(
                name="openreview",
                pattern=_OPENREVIEW_RE,
                canonical_format="OpenReview submission id (>= 8 chars)",
            ),
            CitationStyle(
                name="huggingface",
                pattern=_HF_RE,
                canonical_format="author/repo (Hugging Face slug)",
            ),
        )

    @property
    def ethics_gates(self) -> tuple[EthicsGate, ...]:
        return (
            DatasetLicenseGate(),
            DatasetPIIGate(),
            CompetitiveFairComparisonGate(),
            DatasetLeakageGate(),
        )


ML_SHELL = MLShell()


__all__ = ["ML_SHELL", "MLShell"]
