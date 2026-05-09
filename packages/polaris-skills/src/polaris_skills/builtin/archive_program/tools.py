"""Tools for the ``archive-program`` skill.

Snapshot semantics: copy + hash. We refuse to overwrite an existing
target (force snapshot-and-write). The manifest is JSON sorted by
relative path for byte-stable diffs.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from polaris_core.permissions import ActionKind, ResearchAction
from polaris_core.tools import Tool, ToolError


@dataclass
class ArchiveWorkspace:
    program_dir: Path

    @classmethod
    def open(cls, program_dir: Path | str) -> ArchiveWorkspace:
        return cls(program_dir=Path(program_dir))


_WS: ArchiveWorkspace | None = None


def set_workspace(ws: ArchiveWorkspace) -> None:
    global _WS
    _WS = ws


def get_workspace() -> ArchiveWorkspace:
    if _WS is None:
        raise ToolError("archive-program: workspace not configured")
    return _WS


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65_536), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


def _build_manifest(root: Path) -> dict[str, str]:
    manifest: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        manifest[rel] = _sha256_file(p)
    return manifest


class ArchiveProgramTool(Tool):
    def __init__(self) -> None:
        super().__init__("archive_program", "Snapshot the program directory to a target.")

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        target = arguments.get("target_dir", "")
        if not isinstance(target, str) or not target.strip():
            raise ToolError("archive_program: 'target_dir' required")
        target_path = Path(target)
        if target_path.exists() and any(target_path.iterdir()):
            raise ToolError(
                f"archive_program: refuse to write into non-empty {target!r}; "
                "use a fresh directory"
            )
        target_path.mkdir(parents=True, exist_ok=True)
        # Copy every file (preserve structure).
        for p in ws.program_dir.rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(ws.program_dir)
            dst = target_path / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst)
        manifest = _build_manifest(target_path)
        manifest_path = target_path / "archive-manifest.json"
        manifest_path.write_text(
            json.dumps(
                {
                    "source": str(ws.program_dir),
                    "file_count": len(manifest),
                    "files": manifest,
                },
                indent=2,
                sort_keys=True,
            ),
            encoding="utf-8",
        )
        return f"archived: {len(manifest)} files → {target_path}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        # Writes outside the program directory → bridge will deny by default
        # (FS_WRITE_OUTSIDE always-deny). Operator must opt in via YOLO or
        # by explicitly allow-listing the archive root in a future hook.
        return ResearchAction(
            kind=ActionKind.FS_WRITE_OUTSIDE,
            summary=f"archive program to {arguments.get('target_dir', '')!r}",
            target=str(arguments.get("target_dir", "")),
        )
