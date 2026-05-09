"""SKILL.md frontmatter parser + ``SkillManifest`` dataclass.

Frontmatter format (YAML subset; same parser as the wiki):

    ---
    name: "research-lit"
    description: "Run a literature survey for a question."
    version: "0.1.0"
    when_to_use: "When the program needs a survey of existing work."
    requires_evidence: true
    tools_module: "tools"            # optional, default `tools`
    bright_lines: []
    ---

    # The Skill body in markdown ...

The body is preserved verbatim and shown to the executor model when the
skill is selected.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


class SkillManifestError(ValueError):
    """Raised when SKILL.md frontmatter is malformed."""


@dataclass
class SkillManifest:
    """Parsed metadata for one skill."""

    name: str
    description: str
    version: str
    when_to_use: str
    body: str
    requires_evidence: bool = False
    tools_module: str = "tools"
    bright_lines: list[str] = field(default_factory=list)
    extras: dict[str, Any] = field(default_factory=dict)
    source_path: Path | None = None

    @property
    def package_dir(self) -> Path:
        """Directory containing the SKILL.md (and the optional tools.py)."""
        if self.source_path is None:
            raise SkillManifestError(
                "SkillManifest.source_path is unset; was the manifest "
                "constructed in-memory rather than loaded from disk?"
            )
        return self.source_path.parent

    def render_for_model(self) -> str:
        """One-shot string the executor model can paste into context.

        Includes the manifest summary header followed by the body, so a
        model browsing skills can reason about applicability without
        re-loading the file.
        """
        header = (
            f"## Skill: {self.name} (v{self.version})\n"
            f"**When to use:** {self.when_to_use}\n"
            f"**Description:** {self.description}\n"
        )
        if self.bright_lines:
            header += f"**Bright lines:** {', '.join(self.bright_lines)}\n"
        return header + "\n---\n" + self.body.strip() + "\n"


_REQUIRED_KEYS: tuple[str, ...] = ("name", "description", "version", "when_to_use")


def _parse_frontmatter_block(raw: str) -> dict[str, Any]:
    """Parse the YAML subset (JSON-encoded scalars + lists)."""
    meta: dict[str, Any] = {}
    for line in raw.splitlines():
        stripped = line.rstrip()
        if not stripped or stripped.lstrip().startswith("#"):
            continue
        if ":" not in stripped:
            raise SkillManifestError(
                f"SKILL.md frontmatter line is not 'key: value': {line!r}"
            )
        key, _, raw_v = stripped.partition(":")
        try:
            meta[key.strip()] = json.loads(raw_v.strip())
        except json.JSONDecodeError as exc:
            raise SkillManifestError(
                f"SKILL.md frontmatter value for {key.strip()!r} is not valid "
                f"JSON: {raw_v.strip()!r}"
            ) from exc
    return meta


def load_manifest(path: Path | str) -> SkillManifest:
    """Read and parse one SKILL.md file."""
    p = Path(path)
    if not p.exists():
        raise SkillManifestError(f"SKILL.md not found: {p}")
    text = p.read_text(encoding="utf-8")
    m = _FRONTMATTER_RE.match(text)
    if not m:
        raise SkillManifestError(
            f"SKILL.md is missing a YAML frontmatter block: {p}"
        )
    meta = _parse_frontmatter_block(m.group(1))
    body = text[m.end():]

    missing = [k for k in _REQUIRED_KEYS if k not in meta]
    if missing:
        raise SkillManifestError(
            f"SKILL.md {p} is missing required key(s): {missing}"
        )
    return SkillManifest(
        name=str(meta["name"]),
        description=str(meta["description"]),
        version=str(meta["version"]),
        when_to_use=str(meta["when_to_use"]),
        body=body,
        requires_evidence=bool(meta.get("requires_evidence", False)),
        tools_module=str(meta.get("tools_module", "tools")),
        bright_lines=[str(b) for b in meta.get("bright_lines", [])],
        extras={
            k: v
            for k, v in meta.items()
            if k
            not in {
                "name",
                "description",
                "version",
                "when_to_use",
                "requires_evidence",
                "tools_module",
                "bright_lines",
            }
        },
        source_path=p,
    )


__all__ = ["SkillManifest", "SkillManifestError", "load_manifest"]
