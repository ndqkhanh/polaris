"""Consolidate cycle callback — run the auto_creator over recent events.

Consolidate is the canonical entry point for skill auto-creation in
v2.2: the heartbeat fires it on a clock, not opportunistically when
the queue is empty. The callback runs :class:`PatternDetector` over
the daemon's HIR events log and produces ``CandidateSkill`` proposals;
promotion to the global registry remains gated by ``BL-PROMOTE-SKILL``
and is *not* performed here.
"""
from __future__ import annotations

from pathlib import Path

from polaris_daemon import CycleCallback, CycleKind, CycleResult

from ..auto_creator import PatternDetector, propose_candidate


def make_consolidate_callback(
    events_path: Path | str,
    *,
    min_length: int = 2,
    max_length: int = 6,
    min_occurrences: int = 2,
) -> CycleCallback:
    """Return a CycleCallback that runs pattern detection + candidate proposal.

    The callback reads from a fixed events.jsonl path so the daemon's
    HIR emitter and the Consolidate cycle stay decoupled. Pass
    ``program_dir / ".polaris" / "events" / "events.jsonl"`` from the
    caller.
    """
    path = Path(events_path)

    def _consolidate(_program_dir: Path) -> CycleResult:
        if not path.exists():
            return CycleResult(
                kind=CycleKind.CONSOLIDATE,
                ok=True,
                created_skills=0,
                detail="consolidate: no-events",
            )
        detector = PatternDetector(path)
        patterns = detector.patterns(
            min_length=min_length,
            max_length=max_length,
            min_occurrences=min_occurrences,
        )
        proposed = 0
        last_name = ""
        for pattern in patterns:
            try:
                candidate = propose_candidate(pattern)
            except ValueError:
                continue
            proposed += 1
            last_name = candidate.name
        return CycleResult(
            kind=CycleKind.CONSOLIDATE,
            ok=True,
            created_skills=proposed,
            detail=f"consolidate: proposed={proposed}",
            extra={"last_candidate": last_name} if last_name else {},
        )

    return _consolidate


__all__ = ["make_consolidate_callback"]
