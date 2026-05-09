"""Phase 2: DomainShell ABC + ShellRegistry tests."""
from __future__ import annotations

import re

import pytest

from polaris_domains import (
    CitationParseError,
    CitationStyle,
    DomainShell,
    EthicsGate,
    EthicsVerdict,
    EvidenceSpec,
    ShellRegistry,
)
from polaris_domains.base import EthicsCheck


class _AlwaysOkGate(EthicsGate):
    def __init__(self) -> None:
        super().__init__("always-ok")

    def evaluate(self, payload: dict) -> EthicsCheck:
        return EthicsCheck(
            gate_name=self.name, verdict=EthicsVerdict.OK, rationale="ok"
        )


class _Shell(DomainShell):
    name = "test"

    @property
    def evidence_specs(self) -> tuple[EvidenceSpec, ...]:
        return (EvidenceSpec(kind="paper", description="d"),)

    @property
    def citation_styles(self) -> tuple[CitationStyle, ...]:
        return (
            CitationStyle(
                name="num",
                pattern=re.compile(r"\b\d{4}\b"),
                canonical_format="four digits",
            ),
        )

    @property
    def ethics_gates(self) -> tuple[EthicsGate, ...]:
        return (_AlwaysOkGate(),)


def test_admits_evidence_kind() -> None:
    s = _Shell()
    assert s.admits_evidence_kind("paper")
    assert not s.admits_evidence_kind("dataset")


def test_parse_citation_returns_style_name_and_id() -> None:
    s = _Shell()
    style, value = s.parse_citation("hello 1234 world")
    assert style == "num"
    assert value == "1234"


def test_parse_citation_no_match_raises() -> None:
    s = _Shell()
    with pytest.raises(CitationParseError):
        s.parse_citation("nothing here")


def test_evaluate_ethics_runs_every_gate() -> None:
    s = _Shell()
    out = s.evaluate_ethics({"any": "thing"})
    assert len(out) == 1
    assert out[0].verdict is EthicsVerdict.OK


def test_registry_register_and_get() -> None:
    reg = ShellRegistry()
    s = _Shell()
    reg.register(s)
    assert reg.has("test")
    assert reg.get("test") is s
    assert reg.names() == ("test",)
    assert len(reg) == 1


def test_registry_duplicate_raises() -> None:
    reg = ShellRegistry()
    reg.register(_Shell())
    with pytest.raises(ValueError):
        reg.register(_Shell())
