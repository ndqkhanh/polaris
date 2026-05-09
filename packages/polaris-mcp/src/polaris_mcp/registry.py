"""Source registry — the SourceRouter's view of available sources.

Each source server registers under a stable ``source_kind`` (one of
:data:`polaris_mcp.SOURCE_KINDS`). The registry keeps per-source
metadata (transport, priority, breaker state) and is the single
source of truth the router walks.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .circuit_breaker import CircuitBreaker
from .schema import SOURCE_KINDS

# Forward reference avoidance — router.SourceServer is a Protocol so this
# would be a circular import in __init__. We accept ``object`` here and
# rely on duck-typing at the registry boundary.


@dataclass
class RegisteredSource:
    """One row in the source registry."""

    kind: str
    server: object              # implements SourceServer protocol
    priority: int = 100         # lower runs first
    enabled: bool = True
    breaker: CircuitBreaker = field(default_factory=CircuitBreaker)
    api_key_required: bool = False
    description: str = ""


class SourceRegistry:
    """Mutable registry of source servers."""

    def __init__(self) -> None:
        self._sources: dict[str, RegisteredSource] = {}

    def register(
        self,
        *,
        kind: str,
        server: object,
        priority: int = 100,
        enabled: bool = True,
        api_key_required: bool = False,
        description: str = "",
        breaker: CircuitBreaker | None = None,
    ) -> RegisteredSource:
        if kind not in SOURCE_KINDS:
            raise ValueError(
                f"registry: unknown source_kind {kind!r}; expected one of {SOURCE_KINDS}"
            )
        if kind in self._sources:
            raise ValueError(f"registry: source {kind!r} already registered")
        row = RegisteredSource(
            kind=kind,
            server=server,
            priority=priority,
            enabled=enabled,
            api_key_required=api_key_required,
            description=description,
            breaker=breaker or CircuitBreaker(),
        )
        self._sources[kind] = row
        return row

    def deregister(self, kind: str) -> None:
        self._sources.pop(kind, None)

    def get(self, kind: str) -> RegisteredSource | None:
        return self._sources.get(kind)

    def all(self) -> tuple[RegisteredSource, ...]:
        return tuple(self._sources.values())

    def enabled(self) -> tuple[RegisteredSource, ...]:
        return tuple(s for s in self._sources.values() if s.enabled)

    def __contains__(self, kind: str) -> bool:
        return kind in self._sources

    def __len__(self) -> int:
        return len(self._sources)


__all__ = ["RegisteredSource", "SourceRegistry"]
