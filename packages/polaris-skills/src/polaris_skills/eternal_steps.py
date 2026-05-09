"""P22.1 follow-through — intra-workflow phase boundaries.

Most polaris-skills workflows are *sync* functions of the form
``run(program_dir, **kw) -> Result``. The polaris-daemon
``eternal_adapter`` already wraps each whole-workflow call as a single
journaled Restate step — durable across kills *between* workflows but
not *inside* one.

This module adds intra-workflow durability via :func:`phase`. A workflow
that does

::

    review = phase("review", lambda: review_loop.run(messages_a))
    camera = phase("camera_ready", lambda: cam_loop.run(messages_b))
    archive = phase("archive", lambda: arc_loop.run(messages_c))

gets per-phase replay: kill mid-camera-ready → restart with the same
Restate invocation id → ``review``'s outcome is replayed from the
journal, ``camera_ready`` re-runs, ``archive`` runs fresh. The phase
mechanism rides on the **activity** table (cross-call sync memoization),
which keeps the helper synchronous so existing workflow signatures
never change.

Outside an Eternal context (tests, direct invocation, REPL drivers),
``phase`` is a pass-through — it just calls ``fn()`` and returns.
"""
from __future__ import annotations

import dataclasses
import json
from typing import Any, Callable, TypeVar

from harness_eternal.restate.runtime import _current_ctx

T = TypeVar("T")


def _phase_key(invocation_id: str, name: str) -> str:
    return f"{invocation_id}:phase:{name}"


def phase(name: str, fn: Callable[[], T]) -> T:
    """Run ``fn()`` as a journaled phase inside the current workflow.

    On replay (same invocation_id, same phase name): returns the recorded
    result without invoking ``fn``. Outside an Eternal workflow context:
    pass-through (no journal writes).

    The phase result must be JSON-serialisable. Dataclasses are converted
    to dicts via :func:`dataclasses.asdict`; other non-JSON values can be
    serialised by passing a custom ``serialize`` argument (see
    :func:`phase_with_serializer`).
    """
    return phase_with_serializer(name, fn, serialize=_default_serialize, deserialize=lambda x: x)


def phase_with_serializer(
    name: str,
    fn: Callable[[], T],
    *,
    serialize: Callable[[T], Any],
    deserialize: Callable[[Any], T],
) -> T:
    """Like :func:`phase` but with an explicit (de)serializer pair.

    Useful when the phase returns a non-JSON-friendly object (e.g., a
    workspace handle holding open files). The deserializer is called on
    the recorded JSON value; production usually pairs this with a
    "rehydrate from disk" function that re-opens the artefact.
    """
    ctx = _current_ctx.get()
    if ctx is None:
        # Pass-through path (not in an Eternal workflow).
        return fn()

    journal = ctx.runtime.journal
    key = _phase_key(ctx.invocation_id, name)

    recorded = journal.lookup_activity(key)
    if recorded is not None:
        return deserialize(recorded)

    result = fn()
    payload = serialize(result)
    journal.record_activity(idempotency_key=key, result=payload)
    return result


def _default_serialize(value: Any) -> Any:
    """Best-effort JSON-friendly serialization."""
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return dataclasses.asdict(value)
    if isinstance(value, (list, tuple)):
        return [_default_serialize(item) for item in value]
    if isinstance(value, dict):
        return {str(k): _default_serialize(v) for k, v in value.items()}
    # Fallback — best-effort string repr; the deserializer is the workflow's
    # responsibility to know what to do with it.
    return json.loads(json.dumps(value, default=str))


def loop_outcome_phase(name: str, fn: Callable[[], Any]) -> Any:
    """Phase wrapper specialised for :class:`polaris_core.loop.LoopOutcome`.

    Knows how to round-trip a ``LoopOutcome`` through JSON. Workflows that
    journal ``loop.run(...)`` calls should prefer this over plain
    :func:`phase` so the deserialised value is the right type.
    """
    from polaris_core.loop import LoopOutcome

    def _serialize(outcome) -> dict:
        return dataclasses.asdict(outcome)

    def _deserialize(payload: dict):
        return LoopOutcome(**payload)

    return phase_with_serializer(
        name, fn, serialize=_serialize, deserialize=_deserialize
    )


__all__ = ["phase", "phase_with_serializer", "loop_outcome_phase"]
