"""Heartbeat cycle callbacks for the v2.2 P28 daemon scheduler.

Three callbacks slot into ``polaris_daemon.Heartbeat``:

* :func:`make_reflect_callback` — records a per-heartbeat note in the
  ReasoningBank summarising recent activity.
* :func:`make_consolidate_callback` — runs the auto_creator pattern
  detector and proposes candidate skills (promotion remains
  ``BL-PROMOTE-SKILL``-gated).
* :func:`make_redirect_callback` — surfaces a pivot intent when the
  ReasoningBank shows recent heuristics under-performing.

Each callback is a thin closure over the dependencies it needs, so the
daemon can mix-and-match without coupling to concrete state singletons.
"""
from __future__ import annotations

from .consolidate import make_consolidate_callback
from .redirect import make_redirect_callback
from .reflect import make_reflect_callback

__all__ = [
    "make_consolidate_callback",
    "make_redirect_callback",
    "make_reflect_callback",
]
