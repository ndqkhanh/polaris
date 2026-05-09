"""Sponsor reports + collaborator handoff packages — block 12.

Two outputs live here:

- :func:`sponsor_report` — markdown summary of the program's progress
  since a given timestamp: claims emitted, runs completed, cost burned.
- :func:`package_handoff` — JSON envelope listing every artefact
  needed to hand the program to another human (graph + wiki + ledger
  paths + open task ids).

Both are pure functions over the on-disk program; they don't write
back to the program directory unless the caller asks.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from polaris_core.memory import NodeKind, ProgramGraph, ProvenanceLedger, ResearchWiki

from .budget import BudgetTracker
from .lab_notebook import LabNotebook


@dataclass(frozen=True)
class SponsorReport:
    """Markdown sponsor report."""

    program_dir: Path
    since_ts: float
    body: str
    claims_emitted: int
    runs_completed: int
    cost_usd: float


def sponsor_report(
    program_dir: Path | str,
    *,
    since_ts: float = 0.0,
) -> SponsorReport:
    """Render a markdown report covering everything since ``since_ts``."""
    program_dir = Path(program_dir)
    graph = ProgramGraph(program_dir)
    ledger = ProvenanceLedger(program_dir)
    notebook = LabNotebook(program_dir)
    tracker = BudgetTracker(program_dir / ".polaris" / "events")

    new_claims = [c for c in ledger.all() if c.emitted_ts >= since_ts]
    closed_runs = [
        e for e in notebook.all()
        if e.record.ended_ts and e.record.ended_ts >= since_ts
    ]
    open_tasks = [
        n for n in graph.nodes_of_kind(NodeKind.TASK)
        if n.data.get("status", "open") == "open"
    ]

    lines = [
        f"# Sponsor report — {program_dir.name}",
        "",
        f"Window: since ts={since_ts}",
        "",
        "## Highlights",
        f"- Claims emitted: **{len(new_claims)}**",
        f"- Runs completed: **{len(closed_runs)}**",
        f"- Cost burned (this session): **${tracker.total_usd():.4f}**",
        f"- Open tasks: **{len(open_tasks)}**",
        "",
        "## Claims",
    ]
    if not new_claims:
        lines.append("_(no new claims in this window)_")
    else:
        for c in new_claims:
            verdict = (c.verdict or {}).get("verdict", "(unaudited)")
            lines.append(
                f"- `{c.claim_id}` — {c.text[:120]}…  *(verdict: {verdict})*"
            )
    lines.append("")
    lines.append("## Runs")
    if not closed_runs:
        lines.append("_(no runs closed in this window)_")
    else:
        for e in closed_runs:
            metrics = ", ".join(
                f"{k}={v:.4f}" for k, v in e.record.metrics.items()
            )
            lines.append(f"- `{e.record.run_id}` — {metrics or '(no metrics)'}")
    lines.append("")
    lines.append("## Open tasks")
    if not open_tasks:
        lines.append("_(none)_")
    else:
        for t in open_tasks:
            lines.append(f"- `{t.id}` — {t.title}")
    body = "\n".join(lines) + "\n"

    return SponsorReport(
        program_dir=program_dir,
        since_ts=since_ts,
        body=body,
        claims_emitted=len(new_claims),
        runs_completed=len(closed_runs),
        cost_usd=tracker.total_usd(),
    )


@dataclass(frozen=True)
class HandoffPackage:
    """Portable description of a program for collaborator handoff."""

    program_dir: Path
    summary: str
    graph_path: Path
    wiki_path: Path
    ledger_path: Path
    notebook_path: Path
    open_task_ids: tuple[str, ...] = field(default_factory=tuple)
    digest: str = ""

    def to_json(self) -> str:
        return json.dumps(
            {
                "program_dir": str(self.program_dir),
                "summary": self.summary,
                "graph_path": str(self.graph_path),
                "wiki_path": str(self.wiki_path),
                "ledger_path": str(self.ledger_path),
                "notebook_path": str(self.notebook_path),
                "open_task_ids": list(self.open_task_ids),
                "digest": self.digest,
            },
            sort_keys=True,
            indent=2,
        )


def _hash_path(p: Path) -> str:
    """Stable hash of a single file (or empty string for missing)."""
    import hashlib
    if not p.exists() or not p.is_file():
        return ""
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65_536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _handoff_digest(parts: list[str]) -> str:
    """Combine per-artefact hashes + open-task ids into one digest."""
    import hashlib
    h = hashlib.sha256()
    for p in parts:
        h.update(p.encode("utf-8"))
        h.update(b"\n")
    return "sha256:" + h.hexdigest()[:32]


def package_handoff(
    program_dir: Path | str,
    *,
    summary: str = "",
) -> HandoffPackage:
    """Build a handoff envelope without modifying the program."""
    program_dir = Path(program_dir)
    graph = ProgramGraph(program_dir)
    wiki = ResearchWiki(program_dir)
    ledger = ProvenanceLedger(program_dir)
    notebook = LabNotebook(program_dir)
    open_tasks = tuple(
        n.id for n in graph.nodes_of_kind(NodeKind.TASK)
        if n.data.get("status", "open") == "open"
    )
    digest = _handoff_digest(
        [
            _hash_path(graph.nodes_path),
            _hash_path(ledger.path),
            _hash_path(notebook.path),
            *sorted(open_tasks),
        ]
    )
    return HandoffPackage(
        program_dir=program_dir,
        summary=summary or f"Polaris program at {program_dir}",
        graph_path=graph.nodes_path,
        wiki_path=wiki.root,
        ledger_path=ledger.path,
        notebook_path=notebook.path,
        open_task_ids=open_tasks,
        digest=digest,
    )


__all__ = ["HandoffPackage", "SponsorReport", "package_handoff", "sponsor_report"]
