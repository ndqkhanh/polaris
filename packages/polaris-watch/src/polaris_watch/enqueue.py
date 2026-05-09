"""Adapter that drops watch survivors into the daemon backlog.

The daemon owns the backlog format. Until the daemon's idle-policy
hook lands (P23 follow-up) this function emits a list of dicts in
the agreed shape so the daemon can consume them as a batch.
"""
from __future__ import annotations

from typing import Iterable

from .targets import WatchHit


def enqueue_triage_tasks(hits: Iterable[WatchHit], *, program_id: str) -> list[dict]:
    """Convert watch hits into backlog entries for the ``idea-triage`` skill."""
    out: list[dict] = []
    for h in hits:
        out.append({
            "kind": "triage",
            "program_id": program_id,
            "skill": "idea-triage",
            "args": {
                "title": h.title,
                "summary": h.summary,
                "url": h.url,
                "target_id": h.target_id,
                "target_kind": h.target_kind,
                "published": h.published,
            },
        })
    return out


__all__ = ["enqueue_triage_tasks"]
