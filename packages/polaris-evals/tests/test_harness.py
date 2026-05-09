"""Phase 1g: combined harness tests against a pre-populated program dir."""
from __future__ import annotations

from pathlib import Path

from polaris_core.memory import Evidence, ProvenanceLedger, ResearchWiki
from polaris_evals import EvalThresholds, run_program_evals


def _seed(tmp_path: Path) -> None:
    """Create a tiny synthetic program dir."""
    wiki = ResearchWiki(tmp_path)
    wiki.write(
        title="Summary: Paper One",
        body="Stale indices and retriever drift cause RAG failures.",
        slug="summary-paper-one",
        tags=["lit-survey"],
    )
    wiki.write(
        title="Summary: Paper Two",
        body="Prompt poisoning and retriever drift are documented in EMNLP.",
        slug="summary-paper-two",
        tags=["lit-survey"],
    )
    wiki.write(
        title="Synthesis: RAG failures",
        body=(
            "Stale indices and retriever drift dominate RAG failure modes. "
            "Prompt poisoning is documented but rarer."
        ),
        slug="synthesis-rag",
        tags=["lit-survey"],
    )
    led = ProvenanceLedger(tmp_path)
    led.append(
        claim_id="c-rag-1",
        text="Stale indices and retriever drift dominate RAG failure modes.",
        emitted_by="claude-3-5",
        evidence=[
            Evidence(kind="paper", locator="paper:rag-001"),
            Evidence(kind="paper", locator="paper:rag-002"),
        ],
        verdict={"reviewer_model_id": "gpt-4o", "verdict": "supported"},
    )


def test_run_program_evals_passes_on_well_grounded_program(tmp_path: Path) -> None:
    _seed(tmp_path)
    report = run_program_evals(
        tmp_path,
        thresholds=EvalThresholds(
            min_faithfulness=0.5,
            min_coverage=0.5,
            require_invariant=True,
        ),
        model_family_index={
            "claude-3-5": "anthropic",
            "gpt-4o": "openai",
        },
        evidence_loader=lambda loc: {
            "paper:rag-001": "Stale indices cause RAG failures.",
            "paper:rag-002": "Retriever drift dominates failure modes.",
        }.get(loc, ""),
    )
    assert report.faithfulness_pass
    assert report.coverage_pass
    assert report.invariant_pass
    assert report.all_pass


def test_run_program_evals_fails_when_invariant_violates(tmp_path: Path) -> None:
    _seed(tmp_path)
    report = run_program_evals(
        tmp_path,
        thresholds=EvalThresholds(
            min_faithfulness=0.0, min_coverage=0.0, require_invariant=True
        ),
        model_family_index={"claude-3-5": "anthropic", "gpt-4o": "anthropic"},
    )
    assert report.invariant is not None
    assert report.invariant.passed is False
    assert report.all_pass is False


def test_run_program_evals_skips_invariant_when_no_index(tmp_path: Path) -> None:
    _seed(tmp_path)
    report = run_program_evals(tmp_path, thresholds=EvalThresholds(require_invariant=False))
    # No model_family_index supplied → invariant skipped; require_invariant
    # is False so this is allowed.
    assert report.invariant is None
    assert report.invariant_pass is True
    assert any("invariant" in n.lower() for n in report.notes)


def test_run_program_evals_fails_when_no_claims(tmp_path: Path) -> None:
    # Empty program: no claims at all.
    report = run_program_evals(tmp_path)
    # No claims → faithfulness dict is empty → faithfulness_pass is False
    assert report.faithfulness == {}
    assert report.faithfulness_pass is False
    assert report.all_pass is False
