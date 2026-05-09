"""Skill discovery — walk a directory tree, find every SKILL.md.

Multiple skills can live in the same root, each in its own subdirectory.
We deliberately use one-skill-per-directory so an optional ``tools.py``
sibling is unambiguous.
"""
from __future__ import annotations

from pathlib import Path

from .manifest import SkillManifest, load_manifest


def discover(root: Path | str) -> list[SkillManifest]:
    """Return every SKILL.md found under ``root`` (recursive)."""
    root_path = Path(root)
    if not root_path.exists():
        return []
    out: list[SkillManifest] = []
    for skill_md in sorted(root_path.rglob("SKILL.md")):
        out.append(load_manifest(skill_md))
    return out


__all__ = ["discover"]
