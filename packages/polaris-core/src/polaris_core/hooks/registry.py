"""Hook registry + dispatcher.

Hooks are registered by name. Dispatch is in registration order; the
first ``ok=False`` short-circuits the rest. The dispatcher returns
``(all_results, vetoed_by)``: callers usually only care whether any
hook vetoed.
"""
from __future__ import annotations

from typing import Any

from .base import Hook, HookContext, HookKind, HookResult


class HookRegistry:
    """In-memory hook registry.

    Phase 1c is in-memory only. Daemon-mode multiprocess hook fan-out
    is a Phase 7 concern.
    """

    def __init__(self) -> None:
        self._by_kind: dict[HookKind, list[Hook]] = {k: [] for k in HookKind}
        self._all: dict[str, Hook] = {}

    def register(self, hook: Hook) -> None:
        if hook.name in self._all:
            raise ValueError(f"hook {hook.name!r} already registered")
        self._all[hook.name] = hook
        for k in hook.kinds:
            self._by_kind[k].append(hook)

    def hooks_for(self, kind: HookKind) -> tuple[Hook, ...]:
        return tuple(self._by_kind[kind])

    def __len__(self) -> int:
        return len(self._all)

    def dispatch(
        self,
        kind: HookKind,
        payload: Any,
        extras: dict[str, Any] | None = None,
    ) -> tuple[tuple[HookResult, ...], Hook | None]:
        """Run hooks for ``kind`` in registration order.

        Returns ``(results, vetoed_by)``. ``vetoed_by`` is the first hook
        that returned ``ok=False``, or ``None`` if all passed.
        """
        ctx = HookContext(kind=kind, payload=payload, extras=dict(extras or {}))
        results: list[HookResult] = []
        for hook in self._by_kind[kind]:
            result = hook.run(ctx)
            results.append(result)
            if not result.ok:
                return tuple(results), hook
        return tuple(results), None


__all__ = ["HookRegistry"]
