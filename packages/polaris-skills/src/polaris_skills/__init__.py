"""Polaris skill engine — block 09.

Public API:

    from polaris_skills import (
        Skill,
        SkillManifest,
        SkillEngine,
        SkillNotFound,
        SkillError,
        load_manifest,
        discover,
    )

A *skill* is a markdown file (``SKILL.md``) with YAML frontmatter
declaring its name, description, when_to_use, version, and an optional
list of tool factories. The engine walks a directory, parses each
manifest, and (optionally) imports a sibling ``tools.py`` to register
typed tools into a ``ToolRegistry``.
"""
from __future__ import annotations

__version__ = "0.1.0"

from .discovery import discover
from .engine import Skill, SkillEngine, SkillError, SkillNotFound
from .manifest import SkillManifest, load_manifest

__all__ = [
    "Skill",
    "SkillEngine",
    "SkillError",
    "SkillManifest",
    "SkillNotFound",
    "__version__",
    "discover",
    "load_manifest",
]
