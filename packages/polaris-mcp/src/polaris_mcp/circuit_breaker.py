"""Per-source circuit breaker.

Three states (closed → open → half-open) follow the standard pattern:

- ``closed``    — requests pass through; consecutive failures count up.
- ``open``      — requests short-circuit; cooldown timer runs.
- ``half_open`` — after cooldown, allow a probe request; success closes
                  the breaker, failure re-opens for another cooldown.

The breaker is purely structural — it tracks success / failure events
the caller pushes in. It does not classify *what* counts as failure;
the source server decides that (HTTP 5xx is failure, HTTP 4xx is the
caller's mistake and should not trip).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass
class CircuitBreaker:
    """Per-source breaker state."""

    failure_threshold: int = 5
    cooldown_seconds: float = 60.0
    state: CircuitState = CircuitState.CLOSED
    consecutive_failures: int = 0
    opened_at: float = 0.0
    consecutive_successes: int = 0   # in half-open
    half_open_required_successes: int = 1
    failures_total: int = field(default=0)
    successes_total: int = field(default=0)

    def allow(self) -> bool:
        """Return True if the next request is allowed."""
        if self.state is CircuitState.CLOSED:
            return True
        if self.state is CircuitState.OPEN:
            if time.time() - self.opened_at >= self.cooldown_seconds:
                self.state = CircuitState.HALF_OPEN
                self.consecutive_successes = 0
                return True
            return False
        # half_open
        return True

    def record_success(self) -> None:
        self.successes_total += 1
        if self.state is CircuitState.HALF_OPEN:
            self.consecutive_successes += 1
            if self.consecutive_successes >= self.half_open_required_successes:
                self.state = CircuitState.CLOSED
                self.consecutive_failures = 0
                self.opened_at = 0.0
        else:
            self.consecutive_failures = 0

    def record_failure(self) -> None:
        self.failures_total += 1
        if self.state is CircuitState.HALF_OPEN:
            # Half-open probe failed — re-open with fresh cooldown.
            self.state = CircuitState.OPEN
            self.opened_at = time.time()
            self.consecutive_successes = 0
            return
        self.consecutive_failures += 1
        if self.consecutive_failures >= self.failure_threshold:
            self.state = CircuitState.OPEN
            self.opened_at = time.time()


__all__ = ["CircuitBreaker", "CircuitState"]
