"""Phase 7c: handoff digest stability."""
from __future__ import annotations

from pathlib import Path

from polaris_core.memory import (
    EdgeKind,
    Evidence,
    NodeKind,
    ProgramGraph,
    ProvenanceLedger,
    ResearchWiki,
)
from polaris_ops import package_handoff


def _seed(tmp_path: Path) -> None:
    g = ProgramGraph(tmp_path)
    g.add_node("program", NodeKind.PROGRAM, title="P")
    g.add_node("task-1", NodeKind.TASK, title="A", data={"status": "open"})
    g.add_edge("program", "task-1", EdgeKind.MOTIVATES)
    w = ResearchWiki(tmp_path)
    w.write(title="X", body="hi")
    led = ProvenanceLedger(tmp_path)
    led.append(
        claim_id="c-1",
        text="claim text",
        emitted_by="m",
        evidence=[Evidence(kind="paper", locator="paper:1")],
    )


def test_handoff_digest_is_present_and_prefixed(tmp_path: Path) -> None:
    _seed(tmp_path)
    pkg = package_handoff(tmp_path)
    assert pkg.digest.startswith("sha256:")
    assert len(pkg.digest) >= 16


def test_handoff_digest_changes_when_task_added(tmp_path: Path) -> None:
    _seed(tmp_path)
    digest_before = package_handoff(tmp_path).digest
    g = ProgramGraph(tmp_path)
    g.add_node("task-2", NodeKind.TASK, title="B", data={"status": "open"})
    digest_after = package_handoff(tmp_path).digest
    assert digest_before != digest_after


def test_handoff_digest_stable_across_calls(tmp_path: Path) -> None:
    _seed(tmp_path)
    a = package_handoff(tmp_path).digest
    b = package_handoff(tmp_path).digest
    assert a == b


def test_handoff_to_json_includes_digest(tmp_path: Path) -> None:
    _seed(tmp_path)
    pkg = package_handoff(tmp_path)
    import json
    payload = json.loads(pkg.to_json())
    assert "digest" in payload
    assert payload["digest"].startswith("sha256:")
