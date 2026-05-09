"""Sandbox abstraction for CodeAgent dispatch (v2.4 P38).

The protocol is provider-agnostic so production wiring (E2B / WASM /
Docker) does not change the dispatcher. The default :class:`LocalSandbox`
is for tests + dry-run development; it does NOT actually sandbox in
the OS sense — that's the production backend's job.

Two structural guards apply to every sandbox:

* ``BL-CODEAGENT-NETWORK`` — :func:`assert_network_allowed` checks the
  destination domain against an allowlist; raises ``NetworkRefusal``
  on miss.
* ``BL-CODEAGENT-FS`` — :func:`is_path_inside_root` verifies a path is
  inside the sandbox root before any write operation; raises
  ``SandboxFsRefusal`` on escape.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Protocol


_BRIGHT_LINE_NETWORK: str = "BL-CODEAGENT-NETWORK"
_BRIGHT_LINE_FS: str = "BL-CODEAGENT-FS"


class NetworkRefusal(RuntimeError):
    """Raised when a sandbox blocks an outbound network call."""

    def __init__(self, host: str, allowlist: Iterable[str]) -> None:
        super().__init__(
            f"{_BRIGHT_LINE_NETWORK}: refusing outbound to {host!r}; "
            f"allowlist={list(allowlist)}"
        )
        self.host = host
        self.bright_line = _BRIGHT_LINE_NETWORK


class SandboxFsRefusal(RuntimeError):
    """Raised when a sandbox blocks a write outside the root."""

    def __init__(self, path: str, root: str) -> None:
        super().__init__(
            f"{_BRIGHT_LINE_FS}: refusing fs op at {path!r}; "
            f"sandbox root is {root!r}"
        )
        self.path = path
        self.root = root
        self.bright_line = _BRIGHT_LINE_FS


@dataclass
class SandboxConfig:
    """Sandbox boundary spec."""

    root: Path
    network_allowlist: tuple[str, ...] = ()
    timeout_s: float = 30.0


class Sandbox(Protocol):
    """Minimal sandbox protocol the dispatcher consumes."""

    config: SandboxConfig

    def execute(self, code: str, *, locals: dict[str, Any] | None = None) -> dict[str, Any]:
        """Run code; return the locals dict captured after execution."""
        ...

    def write_file(self, path: Path | str, content: str) -> Path:
        ...

    def assert_network_allowed(self, host: str) -> None:
        ...


def is_path_inside_root(path: Path | str, root: Path | str) -> bool:
    """True iff ``path`` resolves inside ``root``."""
    try:
        p = Path(path).resolve()
        r = Path(root).resolve()
    except (OSError, ValueError):
        return False
    try:
        p.relative_to(r)
    except ValueError:
        return False
    return True


@dataclass
class LocalSandbox:
    """Local-execution sandbox for tests + dry-run.

    Real production should swap this for an E2B / WASM / Docker
    backend. ``execute`` runs the supplied code with a stripped
    builtins dict so trivially-disallowed names raise on access.
    The fs guard is enforced; the network guard fires on any call.
    """

    config: SandboxConfig

    def execute(self, code: str, *, locals: dict[str, Any] | None = None) -> dict[str, Any]:
        # Restricted builtins: forbid open / __import__ / exec / eval
        # / compile. Real sandboxes apply OS-level isolation; this is
        # the bare hygienic minimum so tests don't accidentally walk
        # off the path.
        safe_builtins = {
            "len": len, "range": range, "min": min, "max": max,
            "sum": sum, "sorted": sorted, "list": list, "dict": dict,
            "tuple": tuple, "set": set, "str": str, "int": int,
            "float": float, "bool": bool, "abs": abs, "round": round,
            "any": any, "all": all, "enumerate": enumerate, "zip": zip,
            "map": map, "filter": filter, "print": print,
        }
        env_globals: dict[str, Any] = {"__builtins__": safe_builtins}
        env_locals: dict[str, Any] = dict(locals or {})
        exec(code, env_globals, env_locals)        # noqa: S102 — sandboxed builtins
        return env_locals

    def write_file(self, path: Path | str, content: str) -> Path:
        target = Path(path)
        if not target.is_absolute():
            target = self.config.root / target
        if not is_path_inside_root(target, self.config.root):
            raise SandboxFsRefusal(str(target), str(self.config.root))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target

    def assert_network_allowed(self, host: str) -> None:
        host = (host or "").strip().lower()
        if not host:
            raise NetworkRefusal(host, self.config.network_allowlist)
        for allowed in self.config.network_allowlist:
            if host == allowed.lower() or host.endswith("." + allowed.lower()):
                return
        raise NetworkRefusal(host, self.config.network_allowlist)


__all__ = [
    "LocalSandbox",
    "NetworkRefusal",
    "Sandbox",
    "SandboxConfig",
    "SandboxFsRefusal",
    "is_path_inside_root",
]
