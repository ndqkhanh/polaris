"""Phase 3: anonymity + embargo gates."""
from __future__ import annotations

from polaris_domains.base import EthicsVerdict
from polaris_skills.writing import (
    AnonymityGate,
    EmbargoGate,
    EmbargoMaterial,
    detect_anonymity_violations,
)


def test_detect_anonymity_violations_finds_github_url() -> None:
    out = detect_anonymity_violations("Code at https://github.com/alice/proj.")
    assert any(v.kind == "github_url" for v in out)


def test_detect_anonymity_violations_finds_email() -> None:
    out = detect_anonymity_violations("Contact alice@example.com please.")
    assert any(v.kind == "email_address" for v in out)


def test_detect_anonymity_violations_finds_orcid() -> None:
    out = detect_anonymity_violations("ORCID 0000-0002-1825-0097.")
    assert any(v.kind == "orcid" for v in out)


def test_detect_anonymity_violations_forbidden_author() -> None:
    out = detect_anonymity_violations(
        "Alice did the work.", forbidden_authors=("Alice",)
    )
    assert any(v.kind == "author_name" for v in out)


def test_anonymity_gate_blocks_hard_leak() -> None:
    g = AnonymityGate()
    v = g.evaluate({"text": "Code at https://github.com/me/proj"})
    assert v.verdict is EthicsVerdict.BLOCK


def test_anonymity_gate_review_only_for_keyword() -> None:
    g = AnonymityGate()
    v = g.evaluate({"text": "We thank our institute for support."})
    assert v.verdict is EthicsVerdict.REVIEW


def test_anonymity_gate_passes_clean_text() -> None:
    g = AnonymityGate()
    v = g.evaluate({"text": "Plain text body without identifying info."})
    assert v.verdict is EthicsVerdict.OK


def test_embargo_gate_blocks_when_under_embargo() -> None:
    g = EmbargoGate(
        embargoed=(
            EmbargoMaterial(citation_key="secret", embargo_until_iso="2027-01-01"),
        )
    )
    v = g.evaluate({"citation_keys": ("secret",), "now_iso": "2026-06-01"})
    assert v.verdict is EthicsVerdict.BLOCK
    assert v.metadata == {"blocked": ["secret"]}


def test_embargo_gate_passes_after_release_date() -> None:
    g = EmbargoGate(
        embargoed=(
            EmbargoMaterial(citation_key="secret", embargo_until_iso="2024-01-01"),
        )
    )
    v = g.evaluate({"citation_keys": ("secret",), "now_iso": "2026-06-01"})
    assert v.verdict is EthicsVerdict.OK


def test_embargo_gate_passes_when_uncited() -> None:
    g = EmbargoGate(
        embargoed=(
            EmbargoMaterial(citation_key="secret", embargo_until_iso="2030-01-01"),
        )
    )
    v = g.evaluate({"citation_keys": ("public",), "now_iso": "2026-06-01"})
    assert v.verdict is EthicsVerdict.OK
