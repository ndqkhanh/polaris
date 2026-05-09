"""Cross-source triangulation tests (P25)."""
from __future__ import annotations

from polaris_core.memory import Evidence
from polaris_evals import Verdict, source_diversity, triangulate


def _ev(source_kind: str, locator: str = "x") -> Evidence:
    return Evidence(kind="paper", locator=locator, source_kind=source_kind, hash="h")


def test_diversity_zero_for_empty() -> None:
    assert source_diversity([]) == 0.0


def test_diversity_one_per_kind() -> None:
    rows = [_ev("arxiv", "a"), _ev("crossref", "b"), _ev("openalex", "c")]
    assert source_diversity(rows) == 1.0


def test_unverifiable_no_evidence() -> None:
    v = triangulate("the model achieves 92.5", [])
    assert v.verdict is Verdict.UNVERIFIABLE


def test_partial_when_no_bodies_but_multi_source() -> None:
    rows = [_ev("arxiv", "a"), _ev("crossref", "b")]
    v = triangulate("the model achieves 92.5", rows)
    assert v.verdict is Verdict.PARTIAL
    assert v.diversity == 1.0


def test_unverifiable_when_no_bodies_single_source() -> None:
    rows = [_ev("arxiv", "a"), _ev("arxiv", "b")]
    v = triangulate("claim", rows)
    assert v.verdict is Verdict.UNVERIFIABLE


def test_agree_when_two_sources_concur_on_numbers() -> None:
    rows = [_ev("arxiv", "a"), _ev("crossref", "b")]
    bodies = {
        "a": "We report 92.5 percent accuracy",
        "b": "Performance: 92.5 on the held-out set",
    }
    v = triangulate("the model achieves 92.5", rows, evidence_bodies=bodies)
    assert v.verdict is Verdict.AGREE
    assert v.numeric_agreements >= 2


def test_disagree_on_numeric_conflict() -> None:
    rows = [_ev("arxiv", "a"), _ev("crossref", "b")]
    bodies = {
        "a": "We report 92.5",
        "b": "Performance: 81.0 on the held-out set",
    }
    v = triangulate("the model achieves 92.5", rows, evidence_bodies=bodies)
    assert v.verdict is Verdict.DISAGREE
    assert v.numeric_conflicts >= 1


def test_partial_when_one_agrees_no_conflicts() -> None:
    rows = [_ev("arxiv", "a"), _ev("crossref", "b")]
    bodies = {
        "a": "We report 92.5",
        "b": "Methods section without numbers",
    }
    v = triangulate("the model achieves 92.5", rows, evidence_bodies=bodies)
    assert v.verdict is Verdict.PARTIAL
    assert v.numeric_agreements == 1
