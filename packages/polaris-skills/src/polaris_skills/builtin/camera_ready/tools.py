"""Tools for ``camera-ready`` and ``track-impact``."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from polaris_core.memory import EdgeKind, NodeKind, ProgramGraph
from polaris_core.permissions import ActionKind, ResearchAction
from polaris_core.tools import Tool, ToolError


@dataclass
class CameraReadyWorkspace:
    graph: ProgramGraph
    program_dir: Path
    impact_records: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def open(cls, program_dir: Path | str) -> CameraReadyWorkspace:
        program_dir = Path(program_dir)
        return cls(graph=ProgramGraph(program_dir), program_dir=program_dir)

    @property
    def config_path(self) -> Path:
        return self.program_dir / "polaris-config.json"

    def read_config(self) -> dict[str, Any]:
        if not self.config_path.exists():
            return {}
        return json.loads(self.config_path.read_text(encoding="utf-8"))

    def write_config(self, payload: dict[str, Any]) -> None:
        self.config_path.write_text(
            json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8"
        )


_WS: CameraReadyWorkspace | None = None


def set_workspace(ws: CameraReadyWorkspace) -> None:
    global _WS
    _WS = ws


def get_workspace() -> CameraReadyWorkspace:
    if _WS is None:
        raise ToolError("camera-ready: workspace not configured")
    return _WS


class ShipCameraReadyTool(Tool):
    """Ship the camera-ready version. Bright-lined."""

    def __init__(self) -> None:
        super().__init__(
            "ship_camera_ready",
            "Ship the paper-of-record version. Bright-lined.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        slug = arguments.get("slug", "")
        venue = arguments.get("venue", "")
        doi = arguments.get("doi", "")
        signoff = tuple(arguments.get("signoff_authors", ()) or ())
        if not isinstance(slug, str) or not slug:
            raise ToolError("ship_camera_ready: 'slug' required")
        if not isinstance(venue, str) or not venue.strip():
            raise ToolError("ship_camera_ready: 'venue' required")
        if not isinstance(doi, str) or not doi.strip():
            raise ToolError("ship_camera_ready: 'doi' required")
        if not signoff:
            raise ToolError("ship_camera_ready: 'signoff_authors' required")
        cfg = ws.read_config()
        cfg["camera_ready"] = {
            "slug": slug,
            "venue": venue,
            "doi": doi,
            "signoff_authors": list(signoff),
        }
        ws.write_config(cfg)
        artefact_id = f"artifact:paper:{doi.replace('/', '-')}"
        if not ws.graph.has(artefact_id):
            ws.graph.add_node(
                artefact_id,
                NodeKind.ARTIFACT,
                title=f"camera-ready: {slug}",
                data={"doi": doi, "venue": venue},
            )
        draft_id = f"artifact:draft:{slug}"
        if ws.graph.has(draft_id):
            ws.graph.add_edge(draft_id, artefact_id, EdgeKind.DERIVES_FROM)
        return f"camera-ready shipped: {doi} (venue={venue})"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.CAMERA_READY_SHIP,
            summary=f"ship camera-ready {arguments.get('slug', '')!r}",
            target=str(arguments.get("doi", "")),
        )


class FileRetractionTool(Tool):
    """Initiate a retraction or correction. Bright-lined under BL-RETRACTION."""

    def __init__(self) -> None:
        super().__init__(
            "file_retraction",
            "File a retraction / correction notice. Bright-lined.",
        )

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        doi = arguments.get("doi", "")
        rationale = arguments.get("rationale", "")
        kind = arguments.get("kind", "retraction")  # retraction | correction
        if kind not in {"retraction", "correction"}:
            raise ToolError("file_retraction: 'kind' must be 'retraction' or 'correction'")
        if not isinstance(doi, str) or not doi.strip():
            raise ToolError("file_retraction: 'doi' required")
        if not isinstance(rationale, str) or not rationale.strip():
            raise ToolError("file_retraction: 'rationale' required")
        cfg = ws.read_config()
        history = cfg.setdefault("retractions", [])
        history.append({"doi": doi, "kind": kind, "rationale": rationale})
        ws.write_config(cfg)
        return f"{kind}-filed: {doi}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        return ResearchAction(
            kind=ActionKind.RETRACTION_FILE,
            summary=(
                f"file {arguments.get('kind', 'retraction')!r} for "
                f"{arguments.get('doi', '')!r}"
            ),
            target=str(arguments.get("doi", "")),
        )


class TrackImpactTool(Tool):
    """Record one external impact event (citation, mention, follow-up)."""

    def __init__(self) -> None:
        super().__init__("track_impact", "Record one impact event for the program.")

    def run(self, arguments: dict[str, Any]) -> str:
        ws = get_workspace()
        kind = arguments.get("kind", "")  # citation | mention | follow_up
        source = arguments.get("source", "")
        ref = arguments.get("ref", "")
        if kind not in {"citation", "mention", "follow_up"}:
            raise ToolError("track_impact: 'kind' must be one of citation|mention|follow_up")
        if not isinstance(source, str) or not source.strip():
            raise ToolError("track_impact: 'source' required")
        if not isinstance(ref, str) or not ref.strip():
            raise ToolError("track_impact: 'ref' required")
        ws.impact_records.append({"kind": kind, "source": source, "ref": ref})
        path = ws.program_dir / "impact.jsonl"
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"kind": kind, "source": source, "ref": ref}, sort_keys=True))
            f.write("\n")
        return f"impact recorded: {kind} from {source}"

    def classify(self, arguments: dict[str, Any]) -> ResearchAction | None:
        del arguments
        return ResearchAction(
            kind=ActionKind.FS_WRITE_PROGRAM,
            summary="record impact event",
            target="impact.jsonl",
        )
