"""Tests for the per-source circuit breaker."""
from __future__ import annotations

import time

from polaris_mcp.circuit_breaker import CircuitBreaker, CircuitState


def test_starts_closed_and_allows() -> None:
    cb = CircuitBreaker()
    assert cb.state is CircuitState.CLOSED
    assert cb.allow() is True


def test_trips_after_threshold_failures() -> None:
    cb = CircuitBreaker(failure_threshold=3, cooldown_seconds=60)
    for _ in range(3):
        cb.record_failure()
    assert cb.state is CircuitState.OPEN
    assert cb.allow() is False


def test_recovers_via_half_open() -> None:
    cb = CircuitBreaker(failure_threshold=2, cooldown_seconds=0.0)
    cb.record_failure()
    cb.record_failure()
    assert cb.state is CircuitState.OPEN
    # Cooldown is zero, so the next allow() flips to half-open.
    assert cb.allow() is True
    assert cb.state is CircuitState.HALF_OPEN
    cb.record_success()
    assert cb.state is CircuitState.CLOSED


def test_half_open_failure_reopens() -> None:
    cb = CircuitBreaker(failure_threshold=1, cooldown_seconds=0.0)
    cb.record_failure()
    assert cb.state is CircuitState.OPEN
    assert cb.allow() is True   # → half-open
    cb.record_failure()
    assert cb.state is CircuitState.OPEN


def test_success_resets_consecutive_failures() -> None:
    cb = CircuitBreaker(failure_threshold=3)
    cb.record_failure()
    cb.record_failure()
    cb.record_success()
    cb.record_failure()
    cb.record_failure()
    assert cb.state is CircuitState.CLOSED   # only 2 in a row, threshold is 3


def test_cooldown_actually_waits() -> None:
    cb = CircuitBreaker(failure_threshold=1, cooldown_seconds=0.05)
    cb.record_failure()
    assert cb.allow() is False
    time.sleep(0.06)
    assert cb.allow() is True   # cooldown elapsed → half-open
