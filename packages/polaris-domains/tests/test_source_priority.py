"""P26 — every shell exposes a source_priority list."""
from __future__ import annotations

from polaris_domains import default_registry
from polaris_mcp import SOURCE_KINDS


def test_every_shell_has_source_priority() -> None:
    reg = default_registry()
    for name in reg.names():
        shell = reg.get(name)
        assert isinstance(shell.source_priority, tuple)
        assert len(shell.source_priority) > 0, f"{name} shell missing source_priority"


def test_priority_entries_are_known_source_kinds() -> None:
    reg = default_registry()
    known = set(SOURCE_KINDS)
    for name in reg.names():
        shell = reg.get(name)
        for kind in shell.source_priority:
            assert kind in known, f"{name} priority lists unknown source_kind {kind!r}"


def test_ml_priority_starts_with_openalex() -> None:
    reg = default_registry()
    ml = reg.get("ml")
    assert ml.source_priority[0] == "openalex"


def test_biomed_priority_prefers_pubmed() -> None:
    reg = default_registry()
    biomed = reg.get("biomed")
    assert biomed.source_priority[0] == "pubmed"


def test_physics_priority_prefers_arxiv() -> None:
    reg = default_registry()
    physics = reg.get("physics")
    assert physics.source_priority[0] == "arxiv"
