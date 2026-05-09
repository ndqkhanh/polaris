"""P22.4 — sleep-time compute cycles for the Polaris daemon.

Implements the Letta sleep-time compute pattern (arXiv:2504.13171) on top
of :class:`harness_eternal.HeartbeatScheduler`. The legacy in-tick Polaris
``Heartbeat`` (REFLECT / CONSOLIDATE / REDIRECT, cadence in minutes-to-hours)
keeps doing what it does. This module adds a *cross-tick* nightly cycle —
``CONSOLIDATE_DEEP`` — whose default cadence is 24h and which performs three
operations the plan §4.3 P22.4 specifies:

* **ReasoningBank distillation** — promote frequently-cited reasoning
  traces into structured strategy items.
* **ProgramGraph entity-link fusion** — merge claim entities that point at
  the same canonical referent.
* **Forget pass** — drop ``valid_at``-expired claims from the active set
  (they remain in the audit log per Polaris's RED-RETRACTED tier).

Each step is a no-op by default. Production hosts plug in a callback via
``--consolidate-deep-callback module:fn`` that wires the real
``polaris_skills.auto_creator``, ``polaris_core.memory.fuse``, and
``polaris_core.ledger.forget_expired`` calls.
"""
from __future__ import annotations

import importlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from harness_eternal import Cycle, HeartbeatScheduler


@dataclass
class DeepConsolidateResult:
    """Per-cycle outcome — written to ``.polaris/eternal/consolidate-deep.jsonl``."""

    fired_at: float
    distilled_traces: int = 0
    fused_entities: int = 0
    forgotten_claims: int = 0
    detail: str = ""

    def to_dict(self) -> dict:
        return {
            "fired_at": self.fired_at,
            "distilled_traces": self.distilled_traces,
            "fused_entities": self.fused_entities,
            "forgotten_claims": self.forgotten_claims,
            "detail": self.detail,
        }


DeepConsolidateCallback = Callable[[Path], DeepConsolidateResult]


def default_consolidate_deep_callback(program_dir: Path) -> DeepConsolidateResult:
    """No-op default — records that the cycle fired but does no work.

    Production deployments override this via the CLI flag
    ``--consolidate-deep-callback``.
    """
    return DeepConsolidateResult(
        fired_at=time.time(), detail="default-noop callback"
    )


def load_callback(spec: str | None) -> DeepConsolidateCallback:
    """Resolve ``module:attribute`` to a callback, or return the default."""
    if spec is None or not spec.strip():
        return default_consolidate_deep_callback
    if ":" not in spec:
        raise ValueError(
            f"--consolidate-deep-callback expects 'module:attr' (got {spec!r})"
        )
    module_name, attr = spec.split(":", 1)
    module = importlib.import_module(module_name)
    return getattr(module, attr)


def register_consolidate_deep(
    *,
    scheduler: HeartbeatScheduler,
    program_dir: Path,
    callback: DeepConsolidateCallback,
    cadence_s: float = 86_400.0,
    log_path: Path | None = None,
) -> None:
    """Register ``CONSOLIDATE_DEEP`` on the supplied scheduler.

    The cycle:
    1. Calls ``callback(program_dir)``.
    2. Appends the :class:`DeepConsolidateResult` to
       ``program_dir/.polaris/eternal/consolidate-deep.jsonl`` (or
       ``log_path`` if supplied).
    3. Returns. The scheduler updates ``last_fired_at`` automatically.
    """
    if log_path is None:
        log_path = (
            Path(program_dir) / ".polaris" / "eternal" / "consolidate-deep.jsonl"
        )
    log_path.parent.mkdir(parents=True, exist_ok=True)

    def _fire() -> None:
        result = callback(Path(program_dir))
        with log_path.open("a") as fh:
            fh.write(json.dumps(result.to_dict()) + "\n")

    scheduler.register(
        Cycle(name="polaris.consolidate_deep", cadence_s=cadence_s, fn=_fire)
    )
