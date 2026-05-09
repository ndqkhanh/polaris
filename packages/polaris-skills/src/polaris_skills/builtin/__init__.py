"""Built-in Polaris skills shipped with the ``polaris-skills`` package.

Each subdirectory holds one skill in the canonical ``SKILL.md +
tools.py`` format. ``builtin_root()`` returns the path so callers can
hand it to :class:`polaris_skills.SkillEngine`.
"""
from __future__ import annotations

from pathlib import Path


def builtin_root() -> Path:
    """Path to the directory containing every built-in SKILL.md tree."""
    return Path(__file__).resolve().parent


__all__ = ["builtin_root"]
