"""Phase 1d: skill discovery tests."""
from __future__ import annotations

from pathlib import Path

from polaris_skills import discover


def _write(dir_path: Path, name: str) -> None:
    dir_path.mkdir(parents=True, exist_ok=True)
    (dir_path / "SKILL.md").write_text(
        "---\n"
        f'name: "{name}"\n'
        'description: "d"\n'
        'version: "0.1.0"\n'
        'when_to_use: "w"\n'
        "---\n\nbody\n",
        encoding="utf-8",
    )


def test_discover_returns_empty_for_missing_root(tmp_path: Path) -> None:
    assert discover(tmp_path / "nope") == []


def test_discover_finds_one(tmp_path: Path) -> None:
    _write(tmp_path / "lit", "research-lit")
    found = discover(tmp_path)
    assert len(found) == 1
    assert found[0].name == "research-lit"


def test_discover_finds_many_sorted(tmp_path: Path) -> None:
    _write(tmp_path / "z" / "skill", "z-skill")
    _write(tmp_path / "a" / "skill", "a-skill")
    _write(tmp_path / "m" / "skill", "m-skill")
    found = discover(tmp_path)
    assert [m.name for m in found] == ["a-skill", "m-skill", "z-skill"]


def test_discover_recurses_through_arbitrary_depth(tmp_path: Path) -> None:
    deep = tmp_path / "a" / "b" / "c" / "d"
    _write(deep, "deep-skill")
    assert {m.name for m in discover(tmp_path)} == {"deep-skill"}
