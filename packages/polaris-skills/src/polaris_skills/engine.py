"""SkillEngine — load + register skills, optionally importing a tools.py.

One engine per session. The engine:

1. Scans a root directory for ``SKILL.md`` files (via :mod:`.discovery`).
2. Parses each manifest into ``SkillManifest``.
3. Optionally imports ``<skill_dir>/<tools_module>.py`` and registers
   any ``Tool`` subclasses found at module top level into the supplied
   ``ToolRegistry``.

Phase 1d does **not** build a routing layer (which skill to invoke for
which prompt) — that lives in Phase 1f's first real workflow and the
``auto_mode`` router in the CLI (Phase 1e).
"""
from __future__ import annotations

import importlib.util
import inspect
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from polaris_core.tools import Tool, ToolRegistry

from .discovery import discover
from .manifest import SkillManifest


class SkillError(RuntimeError):
    """Generic skill engine failure."""


class SkillNotFound(KeyError):
    """Raised when a requested skill name isn't registered."""


@dataclass
class Skill:
    """A loaded skill: its manifest plus the tools it brought in."""

    manifest: SkillManifest
    tools: tuple[Tool, ...] = ()


class SkillEngine:
    """Load, list, look up, and invoke skills.

    Constructor takes the root directory plus the destination
    ``ToolRegistry``. ``load_all()`` walks the root, parses manifests,
    and registers tools. Re-running ``load_all()`` is idempotent — it
    raises if a name conflict appears, since silent overrides are how
    skill systems get confused.
    """

    def __init__(
        self,
        root: Path | str,
        tool_registry: ToolRegistry,
    ) -> None:
        self._root = Path(root)
        self._registry = tool_registry
        self._skills: dict[str, Skill] = {}

    @property
    def root(self) -> Path:
        return self._root

    @property
    def tool_registry(self) -> ToolRegistry:
        return self._registry

    def load_all(self) -> tuple[Skill, ...]:
        """Discover, parse, and register every skill under root."""
        new_skills: list[Skill] = []
        for manifest in discover(self._root):
            if manifest.name in self._skills:
                raise SkillError(
                    f"duplicate skill name {manifest.name!r}: already loaded "
                    f"from {self._skills[manifest.name].manifest.source_path!s}"
                )
            tools = self._maybe_import_tools(manifest)
            for tool in tools:
                self._registry.register(tool)
            skill = Skill(manifest=manifest, tools=tools)
            self._skills[manifest.name] = skill
            new_skills.append(skill)
        return tuple(new_skills)

    def get(self, name: str) -> Skill:
        if name not in self._skills:
            raise SkillNotFound(name)
        return self._skills[name]

    def has(self, name: str) -> bool:
        return name in self._skills

    def __len__(self) -> int:
        return len(self._skills)

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._skills))

    def all(self) -> tuple[Skill, ...]:
        return tuple(self._skills.values())

    # --- internal -------------------------------------------------------

    def _maybe_import_tools(self, manifest: SkillManifest) -> tuple[Tool, ...]:
        tools_path = manifest.package_dir / f"{manifest.tools_module}.py"
        if not tools_path.exists():
            return ()
        try:
            module = self._import_path(
                tools_path,
                qualname=f"polaris_skills._loaded.{manifest.name.replace('-', '_')}",
            )
        except Exception as exc:
            raise SkillError(
                f"skill {manifest.name!r} ships a {manifest.tools_module}.py "
                f"that failed to import: {exc!r}"
            ) from exc
        return tuple(self._extract_tools(module))

    @staticmethod
    def _import_path(path: Path, *, qualname: str):
        spec = importlib.util.spec_from_file_location(qualname, str(path))
        if spec is None or spec.loader is None:
            raise SkillError(f"could not build import spec for {path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    @staticmethod
    def _extract_tools(module) -> Iterable[Tool]:
        for _, value in inspect.getmembers(module):
            if (
                inspect.isclass(value)
                and value is not Tool
                and issubclass(value, Tool)
                and value.__module__ == module.__name__
            ):
                instance = value()
                if not isinstance(instance, Tool):
                    raise SkillError(
                        f"tool factory {value!r} did not return a Tool instance"
                    )
                yield instance


__all__ = ["Skill", "SkillEngine", "SkillError", "SkillNotFound"]
