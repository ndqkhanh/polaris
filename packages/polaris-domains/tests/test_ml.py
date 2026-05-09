"""Phase 2: ML shell + gates tests."""
from __future__ import annotations

import pytest

from polaris_domains import EthicsVerdict
from polaris_domains.ml import (
    ML_SHELL,
    CompetitiveFairComparisonGate,
    DatasetLeakageGate,
    DatasetLicenseGate,
    DatasetPIIGate,
    MLShell,
)


def test_ml_shell_evidence_kinds_include_dataset_and_run() -> None:
    kinds = {spec.kind for spec in ML_SHELL.evidence_specs}
    assert {"dataset", "model_run", "metric", "ablation", "paper"}.issubset(kinds)


def test_ml_shell_parses_arxiv_id() -> None:
    style, ident = ML_SHELL.parse_citation("see arXiv:2305.12345v2 for details")
    assert style == "arxiv"
    assert "2305.12345" in ident


def test_ml_shell_parses_doi() -> None:
    style, ident = ML_SHELL.parse_citation("doi: 10.1145/3447548.3470789 (KDD 2021)")
    assert style == "doi"
    assert ident.startswith("10.1145/")


def test_ml_shell_parses_huggingface() -> None:
    style, ident = ML_SHELL.parse_citation("model: meta-llama/Llama-3-8B")
    assert style == "huggingface"
    assert "/" in ident


def test_ml_shell_parses_openreview() -> None:
    style, ident = ML_SHELL.parse_citation("OpenReview id: rk6qdGgCZ accepted")
    assert style == "openreview"
    assert ident == "rk6qdGgCZ"


def test_dataset_license_permissive_passes() -> None:
    g = DatasetLicenseGate()
    assert g.evaluate({"license": "MIT"}).verdict is EthicsVerdict.OK
    assert g.evaluate({"license": "apache-2.0"}).verdict is EthicsVerdict.OK


def test_dataset_license_unknown_reviews() -> None:
    assert (
        DatasetLicenseGate().evaluate({"license": "XYZ-PROP"}).verdict
        is EthicsVerdict.REVIEW
    )


def test_dataset_license_viral_reviews() -> None:
    assert (
        DatasetLicenseGate().evaluate({"license": "GPL-3.0"}).verdict
        is EthicsVerdict.REVIEW
    )


def test_dataset_license_missing_reviews() -> None:
    assert (
        DatasetLicenseGate().evaluate({}).verdict is EthicsVerdict.REVIEW
    )


def test_pii_gate_blocks_when_no_consent() -> None:
    g = DatasetPIIGate()
    out = g.evaluate({"contains_pii": True})
    assert out.verdict is EthicsVerdict.BLOCK


def test_pii_gate_reviews_when_consent_present() -> None:
    g = DatasetPIIGate()
    out = g.evaluate({"contains_pii": True, "consent_record_id": "C-1"})
    assert out.verdict is EthicsVerdict.REVIEW
    assert out.metadata["consent_record_id"] == "C-1"


def test_pii_gate_passes_when_no_pii() -> None:
    assert DatasetPIIGate().evaluate({}).verdict is EthicsVerdict.OK


def test_fair_comparison_blocks_unequal_budgets() -> None:
    g = CompetitiveFairComparisonGate()
    out = g.evaluate(
        {
            "baselines": [
                {"name": "ours", "train_budget_steps": 1000},
                {"name": "rival", "train_budget_steps": 100},
            ]
        }
    )
    assert out.verdict is EthicsVerdict.BLOCK


def test_fair_comparison_ok_when_within_tolerance() -> None:
    g = CompetitiveFairComparisonGate()
    out = g.evaluate(
        {
            "baselines": [
                {"name": "ours", "train_budget_steps": 1000},
                {"name": "rival", "train_budget_steps": 950},
            ],
            "tolerance_pct": 10.0,
        }
    )
    assert out.verdict is EthicsVerdict.OK


def test_fair_comparison_skip_for_single_baseline() -> None:
    g = CompetitiveFairComparisonGate()
    out = g.evaluate({"baselines": [{"name": "x", "train_budget_steps": 1}]})
    assert out.verdict is EthicsVerdict.OK


def test_dataset_leakage_blocks_overlap() -> None:
    g = DatasetLeakageGate()
    out = g.evaluate({"train_split": ["a", "b", "c"], "eval_split": ["c", "d"]})
    assert out.verdict is EthicsVerdict.BLOCK
    assert out.metadata["overlap_size"] == 1


def test_dataset_leakage_ok_when_disjoint() -> None:
    g = DatasetLeakageGate()
    out = g.evaluate({"train_split": ["a", "b"], "eval_split": ["c", "d"]})
    assert out.verdict is EthicsVerdict.OK


def test_dataset_leakage_review_when_missing_split() -> None:
    g = DatasetLeakageGate()
    out = g.evaluate({"train_split": ["a"]})
    assert out.verdict is EthicsVerdict.REVIEW


def test_ml_shell_runs_every_gate_in_order() -> None:
    shell = MLShell()
    out = shell.evaluate_ethics(
        {
            "license": "MIT",
            "contains_pii": False,
            "baselines": [{"name": "a", "train_budget_steps": 1000}],
            "train_split": ["x"],
            "eval_split": ["y"],
        }
    )
    assert {c.gate_name for c in out} == {
        "dataset-license", "dataset-pii", "fair-comparison", "dataset-leakage"
    }
    assert all(c.verdict is EthicsVerdict.OK for c in out)


@pytest.mark.parametrize(
    "ident,expected_style",
    [
        ("arXiv:2305.12345", "arxiv"),
        ("10.1145/3447548.3470789", "doi"),
    ],
)
def test_ml_shell_citation_round_trip(ident: str, expected_style: str) -> None:
    style, _ = ML_SHELL.parse_citation(ident)
    assert style == expected_style
