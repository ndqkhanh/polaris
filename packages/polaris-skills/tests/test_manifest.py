"""Phase 1d: SKILL.md manifest parser tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_skills import load_manifest
from polaris_skills.manifest import SkillManifestError


def _write_skill(
    dir_path: Path,
    *,
    body: str = "Body of the skill.\n",
    extra_lines: str = "",
) -> Path:
    dir_path.mkdir(parents=True, exist_ok=True)
    path = dir_path / "SKILL.md"
    frontmatter = (
        "---\n"
        'name: "demo-skill"\n'
        'description: "A demo skill."\n'
        'version: "0.1.0"\n'
        'when_to_use: "When the demo flag is set."\n'
        f"{extra_lines}"
        "---\n\n"
    )
    path.write_text(frontmatter + body, encoding="utf-8")
    return path


def test_load_manifest_basic(tmp_path: Path) -> None:
    p = _write_skill(tmp_path / "demo")
    m = load_manifest(p)
    assert m.name == "demo-skill"
    assert m.description == "A demo skill."
    assert m.version == "0.1.0"
    assert m.when_to_use == "When the demo flag is set."
    assert m.body.strip().startswith("Body of the skill")
    assert m.tools_module == "tools"
    assert m.bright_lines == []
    assert m.requires_evidence is False
    assert m.source_path == p
    assert m.package_dir == p.parent


def test_load_manifest_with_extras(tmp_path: Path) -> None:
    p = _write_skill(
        tmp_path / "demo",
        extra_lines=(
            'requires_evidence: true\n'
            'tools_module: "my_tools"\n'
            'bright_lines: ["BL-PUBLISH-PREPRINT"]\n'
            'author: "kane"\n'
        ),
    )
    m = load_manifest(p)
    assert m.requires_evidence is True
    assert m.tools_module == "my_tools"
    assert m.bright_lines == ["BL-PUBLISH-PREPRINT"]
    assert m.extras == {"author": "kane"}


def test_load_manifest_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(SkillManifestError):
        load_manifest(tmp_path / "nope" / "SKILL.md")


def test_load_manifest_missing_frontmatter_raises(tmp_path: Path) -> None:
    p = tmp_path / "SKILL.md"
    p.write_text("just a body, no frontmatter\n", encoding="utf-8")
    with pytest.raises(SkillManifestError) as exc:
        load_manifest(p)
    assert "frontmatter" in str(exc.value).lower()


def test_load_manifest_missing_required_keys_raises(tmp_path: Path) -> None:
    p = tmp_path / "SKILL.md"
    p.write_text(
        "---\n"
        'name: "incomplete"\n'
        "---\n\nbody\n",
        encoding="utf-8",
    )
    with pytest.raises(SkillManifestError) as exc:
        load_manifest(p)
    assert "missing required key" in str(exc.value).lower()


def test_load_manifest_invalid_json_value_raises(tmp_path: Path) -> None:
    p = tmp_path / "SKILL.md"
    p.write_text(
        "---\n"
        'name: not-quoted\n'
        'description: "ok"\n'
        'version: "0.1.0"\n'
        'when_to_use: "when"\n'
        "---\n\nbody\n",
        encoding="utf-8",
    )
    with pytest.raises(SkillManifestError) as exc:
        load_manifest(p)
    assert "valid json" in str(exc.value).lower()


def test_render_for_model_includes_header_and_body(tmp_path: Path) -> None:
    p = _write_skill(tmp_path / "demo", body="Step 1. Do X.\nStep 2. Do Y.\n")
    rendered = load_manifest(p).render_for_model()
    assert "## Skill: demo-skill (v0.1.0)" in rendered
    assert "When to use" in rendered
    assert "Step 1. Do X." in rendered
