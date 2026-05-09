"""Phase 6: biomed / math / physics / social / eng shell tests."""
from __future__ import annotations

import pytest

from polaris_core.permissions import (
    ActionKind,
    PermissionBridge,
    PermissionMode,
    PermissionVerdict,
    ResearchAction,
)
from polaris_domains import (
    EthicsVerdict,
    biomed,
    default_registry,
    eng,
    math,
    physics,
    social,
)


def test_default_registry_contains_all_six_shells() -> None:
    reg = default_registry()
    assert reg.names() == ("biomed", "eng", "math", "ml", "physics", "social")


# ---------- biomed -------------------------------------------------------


def test_biomed_evidence_kinds() -> None:
    kinds = {s.kind for s in biomed.BIOMED_SHELL.evidence_specs}
    assert "clinical_trial" in kinds and "patient_cohort" in kinds


def test_biomed_parses_pmid() -> None:
    style, ident = biomed.BIOMED_SHELL.parse_citation("see PMID:12345678")
    assert style == "pubmed"
    assert ident == "12345678"


def test_biomed_parses_nct() -> None:
    style, ident = biomed.BIOMED_SHELL.parse_citation(
        "registered as NCT01234567 on the registry"
    )
    assert style == "nct"
    assert ident == "NCT01234567"


def test_phi_gate_blocks_when_not_deidentified() -> None:
    g = biomed.PHIGate()
    assert g.evaluate({"contains_phi": True}).verdict is EthicsVerdict.BLOCK
    assert g.evaluate({}).verdict is EthicsVerdict.OK
    assert (
        g.evaluate({"contains_phi": True, "deidentified": True}).verdict
        is EthicsVerdict.REVIEW
    )


def test_irb_approval_gate_blocks_without_id() -> None:
    g = biomed.IRBApprovalGate()
    assert (
        g.evaluate({"cohort_kind": "prospective"}).verdict is EthicsVerdict.BLOCK
    )
    assert (
        g.evaluate(
            {"cohort_kind": "retrospective", "irb_approval_id": "IRB-2026-7"}
        ).verdict
        is EthicsVerdict.OK
    )


# ---------- math ---------------------------------------------------------


def test_math_evidence_kinds() -> None:
    kinds = {s.kind for s in math.MATH_SHELL.evidence_specs}
    assert "theorem" in kinds and "proof" in kinds and "conjecture" in kinds


@pytest.mark.parametrize(
    "raw,expected_style",
    [
        ("see arXiv:2305.12345v1", "arxiv"),
        ("MR1234567 has the result", "mathscinet"),
        ("Zbl 1234.56789 covers it", "zbmath"),
        ("doi: 10.1090/jams/123 is canonical", "doi"),
    ],
)
def test_math_citation_styles(raw: str, expected_style: str) -> None:
    style, _ = math.MATH_SHELL.parse_citation(raw)
    assert style == expected_style


def test_proof_import_closure_blocks_missing() -> None:
    g = math.ProofImportClosureGate()
    out = g.evaluate({"used_imports": ["lemma:a", "lemma:b"], "graph_imports": ["lemma:a"]})
    assert out.verdict is EthicsVerdict.BLOCK
    assert "lemma:b" in out.metadata["missing"]


def test_proof_import_closure_passes_when_complete() -> None:
    g = math.ProofImportClosureGate()
    out = g.evaluate({"used_imports": ["lemma:a"], "graph_imports": ["lemma:a", "lemma:b"]})
    assert out.verdict is EthicsVerdict.OK


# ---------- physics ------------------------------------------------------


def test_physics_evidence_kinds() -> None:
    kinds = {s.kind for s in physics.PHYSICS_SHELL.evidence_specs}
    assert "experiment" in kinds and "simulation" in kinds and "instrument_run" in kinds


def test_physics_parses_inspire() -> None:
    style, ident = physics.PHYSICS_SHELL.parse_citation("INSPIRE-HEP:1234567 is the record")
    assert style == "inspire"
    assert ident == "1234567"


def test_simulation_determinism_blocks_without_seed() -> None:
    g = physics.SimulationDeterminismGate()
    assert (
        g.evaluate({"evidence_kind": "simulation"}).verdict is EthicsVerdict.BLOCK
    )
    assert (
        g.evaluate({"evidence_kind": "simulation", "seed": 0}).verdict
        is EthicsVerdict.OK
    )


def test_simulation_determinism_passes_for_non_simulation() -> None:
    assert (
        physics.SimulationDeterminismGate()
        .evaluate({"evidence_kind": "experiment"})
        .verdict
        is EthicsVerdict.OK
    )


# ---------- social -------------------------------------------------------


def test_social_evidence_kinds() -> None:
    kinds = {s.kind for s in social.SOCIAL_SHELL.evidence_specs}
    assert "survey" in kinds and "interview" in kinds


def test_social_parses_ssrn() -> None:
    style, ident = social.SOCIAL_SHELL.parse_citation("SSRN:1234567 is the working paper")
    assert style == "ssrn"
    assert ident == "1234567"


def test_informed_consent_blocks_without_record() -> None:
    g = social.InformedConsentGate()
    assert (
        g.evaluate({"human_subjects": True}).verdict is EthicsVerdict.BLOCK
    )
    assert (
        g.evaluate(
            {"human_subjects": True, "consent_record_id": "CRC-2026-1"}
        ).verdict
        is EthicsVerdict.OK
    )


# ---------- eng ----------------------------------------------------------


def test_eng_evidence_kinds() -> None:
    kinds = {s.kind for s in eng.ENG_SHELL.evidence_specs}
    assert "prototype" in kinds and "benchmark" in kinds


def test_eng_parses_ieee() -> None:
    style, ident = eng.ENG_SHELL.parse_citation("see IEEE-1234567 for details")
    assert style == "ieee"
    assert ident == "1234567"


def test_artefact_safety_blocks_without_review() -> None:
    g = eng.ArtefactSafetyGate()
    assert (
        g.evaluate({"artefact_kind": "production"}).verdict is EthicsVerdict.BLOCK
    )
    assert (
        g.evaluate(
            {"artefact_kind": "prototype", "safety_review_id": "SR-2026-3"}
        ).verdict
        is EthicsVerdict.OK
    )


# ---------- new bright lines ---------------------------------------------


@pytest.mark.parametrize(
    "kind,expected_code",
    [
        (ActionKind.CLINICAL_TRIAL_PUBLISH, "BL-CLINICAL-PUBLISH"),
        (ActionKind.INSTRUMENT_OPERATE, "BL-INSTRUMENT-OPERATE"),
        (ActionKind.SURVEY_DEPLOY, "BL-SURVEY-DEPLOY"),
        (ActionKind.DEPLOY_PRODUCTION, "BL-DEPLOY-PROD"),
    ],
)
def test_domain_specific_bright_lines_are_wired(
    kind: ActionKind, expected_code: str
) -> None:
    bridge = PermissionBridge(mode=PermissionMode.NORMAL)
    decision = bridge.decide(ResearchAction(kind=kind, summary="x", target="y"))
    assert decision.verdict is PermissionVerdict.ASK
    assert decision.is_bright_line
    assert decision.bright_line is not None
    assert decision.bright_line.code == expected_code
