"""Phase 1d: SkillEngine + Python tool import tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_core.tools import ToolRegistry
from polaris_skills import SkillEngine, SkillError, SkillNotFound


def _write_skill(
    dir_path: Path,
    *,
    name: str = "demo",
    tools_module: str | None = None,
    body: str = "demo body\n",
) -> None:
    dir_path.mkdir(parents=True, exist_ok=True)
    extra = ""
    if tools_module is not None:
        extra = f'tools_module: "{tools_module}"\n'
    (dir_path / "SKILL.md").write_text(
        "---\n"
        f'name: "{name}"\n'
        'description: "d"\n'
        'version: "0.1.0"\n'
        'when_to_use: "w"\n'
        f"{extra}"
        "---\n\n" + body,
        encoding="utf-8",
    )


def _write_tools_module(dir_path: Path, module_name: str = "tools") -> None:
    (dir_path / f"{module_name}.py").write_text(
        '''"""Tools shipped by a skill, used by the engine tests."""
from __future__ import annotations

from polaris_core.tools import Tool


class HelloTool(Tool):
    def __init__(self) -> None:
        super().__init__("hello-skill", "Say hello from a loaded skill.")

    def run(self, arguments: dict) -> str:
        return "hello from a loaded skill"
''',
        encoding="utf-8",
    )


def test_engine_starts_empty(tmp_path: Path) -> None:
    reg = ToolRegistry()
    engine = SkillEngine(tmp_path, reg)
    assert len(engine) == 0
    assert engine.names() == ()
    assert engine.all() == ()


def test_engine_load_all_picks_up_skill(tmp_path: Path) -> None:
    _write_skill(tmp_path / "demo", name="demo-skill")
    reg = ToolRegistry()
    engine = SkillEngine(tmp_path, reg)
    skills = engine.load_all()
    assert len(skills) == 1
    assert engine.has("demo-skill")
    assert engine.get("demo-skill").manifest.name == "demo-skill"


def test_engine_get_missing_raises(tmp_path: Path) -> None:
    reg = ToolRegistry()
    engine = SkillEngine(tmp_path, reg)
    with pytest.raises(SkillNotFound):
        engine.get("nope")


def test_engine_load_all_imports_tools_module(tmp_path: Path) -> None:
    skill_dir = tmp_path / "hello"
    _write_skill(skill_dir, name="hello-skill")
    _write_tools_module(skill_dir)
    reg = ToolRegistry()
    engine = SkillEngine(tmp_path, reg)
    skills = engine.load_all()
    assert len(skills) == 1
    assert "hello-skill" in {s.manifest.name for s in skills}
    assert "hello-skill" in [t.name for t in skills[0].tools]
    # And the tool was registered into the destination registry
    assert "hello-skill" in reg
    result = reg.get("hello-skill").run({})
    assert result == "hello from a loaded skill"


def test_engine_skips_tools_module_when_absent(tmp_path: Path) -> None:
    skill_dir = tmp_path / "no-tools"
    _write_skill(skill_dir, name="no-tools-skill")
    reg = ToolRegistry()
    engine = SkillEngine(tmp_path, reg)
    skills = engine.load_all()
    assert skills[0].tools == ()
    assert len(reg) == 0


def test_engine_respects_custom_tools_module(tmp_path: Path) -> None:
    skill_dir = tmp_path / "custom"
    _write_skill(skill_dir, name="custom-skill", tools_module="my_tools")
    _write_tools_module(skill_dir, module_name="my_tools")
    reg = ToolRegistry()
    engine = SkillEngine(tmp_path, reg)
    engine.load_all()
    assert "hello-skill" in reg


def test_engine_duplicate_names_raise(tmp_path: Path) -> None:
    _write_skill(tmp_path / "a", name="dup")
    _write_skill(tmp_path / "b", name="dup")
    reg = ToolRegistry()
    engine = SkillEngine(tmp_path, reg)
    with pytest.raises(SkillError) as exc:
        engine.load_all()
    assert "duplicate" in str(exc.value).lower()


def test_engine_failed_tools_import_raises_skill_error(tmp_path: Path) -> None:
    skill_dir = tmp_path / "broken"
    _write_skill(skill_dir, name="broken-skill")
    (skill_dir / "tools.py").write_text(
        "this is not valid python because of a syntax error <\n",
        encoding="utf-8",
    )
    reg = ToolRegistry()
    engine = SkillEngine(tmp_path, reg)
    with pytest.raises(SkillError) as exc:
        engine.load_all()
    assert "failed to import" in str(exc.value).lower()
