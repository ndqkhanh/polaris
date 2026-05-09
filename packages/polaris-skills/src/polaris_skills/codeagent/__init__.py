"""CodeAgent dispatch — code-as-tool-call (v2.4 P38).

[smolagents](https://github.com/huggingface/smolagents)' CodeAgent
emits *Python code* as the tool-call surface (~30% fewer steps vs
JSON tool-calls; HF's open-deep-research example hit 55% on GAIA).
This package gives Polaris a code-dispatch primitive with a sandbox
abstraction that mirrors smolagents' (E2B / Modal / Docker / WASM /
local) without taking a hard dependency on any one backend.

Two bright-lines cap the surface:

* ``BL-CODEAGENT-NETWORK`` — outbound network calls outside an
  explicit allowlist are refused.
* ``BL-CODEAGENT-FS`` — file-system writes cannot escape the sandbox
  root.
"""
from __future__ import annotations

from .dispatch import CodeAgentDispatcher, CodeRunResult
from .sandbox import (
    LocalSandbox,
    NetworkRefusal,
    Sandbox,
    SandboxConfig,
    SandboxFsRefusal,
    is_path_inside_root,
)

__all__ = [
    "CodeAgentDispatcher",
    "CodeRunResult",
    "LocalSandbox",
    "NetworkRefusal",
    "Sandbox",
    "SandboxConfig",
    "SandboxFsRefusal",
    "is_path_inside_root",
]
