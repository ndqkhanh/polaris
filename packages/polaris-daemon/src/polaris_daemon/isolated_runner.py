"""P22.6 — Ralph-style fresh-context task isolation.

Spawns a child process whose only state is what it reads from disk
(ProgramGraph + ResearchWiki + ReasoningBank). The parent daemon's
in-memory accumulated context — turn history, LLM message buffer,
chat-thread state — is intentionally not inherited. Empirically validated
by Ralph (`docs/165`) and Deep Researcher 24x7 (`docs/160`).

Wire protocol
-------------
Parent → child (stdin, single line of JSON)::

    {"workflow": "<name>",
     "module": "<importable.module>:<attribute>",
     "program_dir": "<path>",
     "arguments": {...}}

Child → parent (stdout, single line of JSON)::

    {"status": "<workflow status string>",
     "elapsed_s": <float>}

The child imports the workflow lazily — no shared in-memory state with the
parent. On error the child writes ``{"error": "<repr>"}`` and exits 1.
"""
from __future__ import annotations

import importlib
import json
import sys
import time
from pathlib import Path


def main(argv: list[str] | None = None) -> int:  # noqa: ARG001
    raw = sys.stdin.read().strip()
    if not raw:
        sys.stdout.write(json.dumps({"error": "empty stdin"}) + "\n")
        return 1
    try:
        spec = json.loads(raw)
    except json.JSONDecodeError as exc:
        sys.stdout.write(json.dumps({"error": f"bad json: {exc}"}) + "\n")
        return 1

    module_path = spec["module"]
    program_dir = Path(spec["program_dir"])
    arguments = spec.get("arguments", {})

    if ":" not in module_path:
        sys.stdout.write(
            json.dumps({"error": f"module spec must be 'mod:attr' (got {module_path!r})"})
            + "\n"
        )
        return 1
    mod_name, attr = module_path.split(":", 1)
    try:
        module = importlib.import_module(mod_name)
        fn = getattr(module, attr)
    except Exception as exc:  # noqa: BLE001
        sys.stdout.write(json.dumps({"error": f"import failed: {exc!r}"}) + "\n")
        return 1

    started = time.monotonic()
    try:
        status = fn(program_dir, arguments)
    except Exception as exc:  # noqa: BLE001
        sys.stdout.write(json.dumps({"error": repr(exc)}) + "\n")
        return 1
    elapsed = time.monotonic() - started
    sys.stdout.write(json.dumps({"status": status, "elapsed_s": elapsed}) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
