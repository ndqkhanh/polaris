"""DomainShell ABC + supporting value types.

A shell is data + tiny bits of behaviour, not a heavy framework. We
keep the ABC narrow on purpose — every method here is something the
runtime *will* call back into during workflow dispatch.
"""
from __future__ import annotations

import enum
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


class CitationParseError(ValueError):
    """Raised when a domain's citation parser rejects an input."""


@dataclass(frozen=True)
class EvidenceSpec:
    """One evidence kind a shell admits into the provenance ledger."""

    kind: str
    description: str
    locator_hint: str = ""           # human-readable: "arXiv:1234.5678"
    require_hash: bool = True


@dataclass(frozen=True)
class CitationStyle:
    """Regex pack for one citation convention."""

    name: str
    pattern: re.Pattern[str]
    canonical_format: str            # human-readable example

    def parse(self, raw: str) -> str:
        """Return the canonical identifier (last capture group) for ``raw``.

        Patterns SHOULD include exactly one capture group around the
        identifier so the prefix (e.g. ``PMID:``) is stripped from the
        returned id. Patterns without a capture group fall back to the
        full match.
        """
        m = self.pattern.search(raw.strip())
        if m is None:
            raise CitationParseError(
                f"{self.name}: input {raw!r} does not match "
                f"expected format {self.canonical_format!r}"
            )
        if m.groups():
            return m.group(m.lastindex or 1)
        return m.group(0)


class EthicsVerdict(str, enum.Enum):
    """Per-step ethics gate verdict (separate from the Permission Bridge)."""

    OK = "ok"
    REVIEW = "review"
    BLOCK = "block"


@dataclass(frozen=True)
class EthicsCheck:
    """Outcome of one ethics gate evaluation."""

    gate_name: str
    verdict: EthicsVerdict
    rationale: str
    metadata: dict[str, Any] = field(default_factory=dict)


class EthicsGate(ABC):
    """Domain-specific ethics gate — orthogonal to bright lines.

    Bright lines stop *actions*; ethics gates stop *artefacts* (a
    dataset, a claim, a draft) before they reach a side effect. A gate
    returns an :class:`EthicsCheck`; ``verdict=BLOCK`` aborts the
    workflow, ``REVIEW`` queues HITL, ``OK`` proceeds.
    """

    name: str

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def evaluate(self, payload: dict[str, Any]) -> EthicsCheck:
        """Inspect a payload (dataset metadata, claim text, ...) and rule."""


class DomainShell(ABC):
    """Per-discipline shell registered with the runtime."""

    name: str
    """Stable identifier, e.g. ``"ml"``, ``"biomed"``."""

    source_priority: tuple[str, ...] = ()
    """v2.1 P26 — ordered list of preferred ``source_kind`` values for this domain.

    The federation router (block 17) honours this when ranking sources
    for a query whose program declares this shell. Empty tuple means
    the shell expresses no preference; the router falls back to its
    default registry priority.
    """

    @property
    @abstractmethod
    def evidence_specs(self) -> tuple[EvidenceSpec, ...]: ...

    @property
    @abstractmethod
    def citation_styles(self) -> tuple[CitationStyle, ...]: ...

    @property
    @abstractmethod
    def ethics_gates(self) -> tuple[EthicsGate, ...]: ...

    @property
    def description(self) -> str:
        """Short tagline shown in the CLI's `/domains` output."""
        return ""

    def evaluate_ethics(self, payload: dict[str, Any]) -> tuple[EthicsCheck, ...]:
        """Run every gate and return the full verdict list."""
        return tuple(g.evaluate(payload) for g in self.ethics_gates)

    def admits_evidence_kind(self, kind: str) -> bool:
        return any(spec.kind == kind for spec in self.evidence_specs)

    def parse_citation(self, raw: str) -> tuple[str, str]:
        """Try every style; return ``(style_name, canonical_id)`` or raise."""
        last_exc: CitationParseError | None = None
        for style in self.citation_styles:
            try:
                return style.name, style.parse(raw)
            except CitationParseError as exc:
                last_exc = exc
        if last_exc is None:
            raise CitationParseError(
                f"shell {self.name!r} has no citation styles registered"
            )
        raise CitationParseError(
            f"shell {self.name!r}: no citation style accepted {raw!r}"
        )


class ShellRegistry:
    """In-memory registry of loaded domain shells."""

    def __init__(self) -> None:
        self._by_name: dict[str, DomainShell] = {}

    def register(self, shell: DomainShell) -> None:
        if shell.name in self._by_name:
            raise ValueError(f"domain shell {shell.name!r} already registered")
        self._by_name[shell.name] = shell

    def get(self, name: str) -> DomainShell:
        return self._by_name[name]

    def has(self, name: str) -> bool:
        return name in self._by_name

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._by_name))

    def __len__(self) -> int:
        return len(self._by_name)


__all__ = [
    "CitationParseError",
    "CitationStyle",
    "DomainShell",
    "EthicsCheck",
    "EthicsGate",
    "EthicsVerdict",
    "EvidenceSpec",
    "ShellRegistry",
]
