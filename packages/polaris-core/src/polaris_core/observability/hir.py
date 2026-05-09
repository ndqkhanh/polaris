"""HIR (Harness IR) event emitter — block 16.

Phase 1a responsibilities:

- Stable JSONL emission to ``<session_dir>/events.jsonl``.
- Monotonic ``ts`` per emitter instance so two events from the same
  emitter never tie.
- Secrets masking at emit time via the shared regex pack (kept in sync
  with the bright-line gates in block 14).
- Parent-dir auto-creation; the emitter never raises into the loop.

Non-goals (later blocks):

- OTLP exporter sidecar (block 16, later phase).
- Trace viewer UI.
- Multi-process emitter coordination (Phase 7 daemon work).
"""
from __future__ import annotations

import enum
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any


class HIREventKind(str, enum.Enum):
    """Stable taxonomy of every event Polaris's runtime emits.

    Adding a new kind is a backward-compatible change; renaming or
    removing one is not. Consumers (eval harness, sponsor reports,
    skill auto-creator) read by kind, so the enum is the contract.
    """

    # Agent loop lifecycle
    AGENT_LOOP_START = "AgentLoop.start"
    AGENT_LOOP_STEP = "AgentLoop.step"
    AGENT_LOOP_END = "AgentLoop.end"

    # Model calls
    MODEL_CALL = "Model.call"
    MODEL_RESULT = "Model.result"

    # Tool dispatch
    TOOL_CALL = "Tool.call"
    TOOL_RESULT = "Tool.result"

    # Permission + bright-line
    PERMISSION_DECISION = "PermissionBridge.decision"
    BRIGHT_LINE_ESCALATE = "BrightLine.escalate"

    # Hooks
    HOOK_START = "Hook.start"
    HOOK_END = "Hook.end"
    CLAIM_GATE_REJECT = "ClaimGate.reject"

    # Memory
    PROVENANCE_APPEND = "ProvenanceLedger.append"
    GRAPH_NODE_WRITE = "ProgramGraph.node_write"
    GRAPH_EDGE_WRITE = "ProgramGraph.edge_write"

    # Budget
    BUDGET_CAP_HIT = "Budget.cap_hit"
    BUDGET_TIER_DOWNGRADE = "Budget.tier_downgrade"

    # Heartbeat (v2.2 P28 — CORAL-style scheduled cycles)
    HEARTBEAT_REFLECT_START = "Heartbeat.reflect.start"
    HEARTBEAT_REFLECT_END = "Heartbeat.reflect.end"
    HEARTBEAT_CONSOLIDATE_START = "Heartbeat.consolidate.start"
    HEARTBEAT_CONSOLIDATE_END = "Heartbeat.consolidate.end"
    HEARTBEAT_REDIRECT_START = "Heartbeat.redirect.start"
    HEARTBEAT_REDIRECT_END = "Heartbeat.redirect.end"

    # Memory tool-call surface (v2.5 P44 — Letta-style memory ops in HIR)
    MEMORY_CLAIM_EMIT_START = "Memory.claim_emit.start"
    MEMORY_CLAIM_EMIT_END = "Memory.claim_emit.end"
    MEMORY_CLAIM_SEARCH_START = "Memory.claim_search.start"
    MEMORY_CLAIM_SEARCH_END = "Memory.claim_search.end"
    MEMORY_CLAIM_RETRACT = "Memory.claim_retract"
    MEMORY_IMPROVE_START = "Memory.improve.start"
    MEMORY_IMPROVE_END = "Memory.improve.end"


# Secret patterns — kept narrow and well-known. Generic regexes (e.g.
# every long alphanumeric token) cause false positives that confuse log
# readers; the conservative list below catches the formats we know
# leak in practice.
_REDACT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:AKIA|ASIA|AIDA)[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    re.compile(r"\bxox[bpaor]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"-----BEGIN (?:RSA |OPENSSH |DSA |EC )?PRIVATE KEY-----"),
    re.compile(r"\bsk_(?:live|test)_[0-9A-Za-z]{16,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    re.compile(r"[Bb]earer\s+[A-Za-z0-9_\-\.=]{20,}"),
)


def redact(value: str) -> str:
    """Mask any secret-shaped substring in ``value`` with ``[REDACTED]``."""
    out = value
    for pat in _REDACT_PATTERNS:
        out = pat.sub("[REDACTED]", out)
    return out


def _redact_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Recursively redact strings in a payload. Pure function."""
    redacted: dict[str, Any] = {}
    for k, v in payload.items():
        if isinstance(v, str):
            redacted[k] = redact(v)
        elif isinstance(v, dict):
            redacted[k] = _redact_payload(v)
        elif isinstance(v, (list, tuple)):
            redacted[k] = [
                _redact_payload(item) if isinstance(item, dict)
                else (redact(item) if isinstance(item, str) else item)
                for item in v
            ]
        else:
            redacted[k] = v
    return redacted


@dataclass(frozen=True)
class HIREvent:
    """One HIR event. Serialised as JSON-line to disk."""

    ts: float
    kind: HIREventKind
    payload: dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(
            {"ts": self.ts, "kind": self.kind.value, "payload": self.payload},
            sort_keys=True,
            ensure_ascii=False,
        )


class HIREmitter:
    """Append-only JSONL emitter writing to ``session_dir/events.jsonl``.

    Thread-safe: a process-wide lock serialises writes from the same
    emitter instance. Multi-process coordination (daemon mode) is left
    to Phase 7 — the JSONL format makes append-from-multiple-processes
    safe enough for now.
    """

    def __init__(self, session_dir: Path | str) -> None:
        self._dir = Path(session_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path = self._dir / "events.jsonl"
        self._lock = Lock()
        self._last_ts: float = 0.0

    @property
    def path(self) -> Path:
        return self._path

    def _next_ts(self) -> float:
        # time.time() can tie under fast loops; bump by 1us to keep
        # monotonic-per-emitter, which downstream sorters rely on.
        now = time.time()
        if now <= self._last_ts:
            now = self._last_ts + 1e-6
        self._last_ts = now
        return now

    def emit(self, kind: HIREventKind, payload: dict[str, Any] | None = None) -> HIREvent:
        """Write one event. Returns the written event for callers that want it."""
        redacted = _redact_payload(payload or {})
        evt = HIREvent(ts=self._next_ts(), kind=kind, payload=redacted)
        with self._lock:
            with self._path.open("a", encoding="utf-8") as f:
                f.write(evt.to_json())
                f.write("\n")
        return evt


__all__ = ["HIREmitter", "HIREvent", "HIREventKind", "redact"]
