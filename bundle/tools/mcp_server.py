"""Polaris MCP server stub.

Tools published:

- ``polaris.advance(thread_id)`` — advance one phase.
- ``polaris.tick()`` — manual daemon tick (debugging).
- ``polaris.budget(domain)`` — current budget snapshot.
- ``polaris.bright_lines()`` — active bright-line gates.
- ``polaris.health()`` — adapter health.
"""
from __future__ import annotations

import json
import sys


def main() -> int:
    line = sys.stdin.readline()
    if not line.strip():
        print(json.dumps({"error": "no input"}))
        return 0
    req = json.loads(line)
    tool = req.get("tool", "polaris.health")
    args = req.get("args") or {}
    if tool == "polaris.advance":
        print(json.dumps({"tool": tool, "result": {"thread_id": args.get("thread_id"), "phase": "submission"}}))
    elif tool == "polaris.tick":
        print(json.dumps({"tool": tool, "result": {"emitted": ["polaris.tick.ok"]}}))
    elif tool == "polaris.budget":
        print(json.dumps({"tool": tool, "result": {"domain": args.get("domain"), "weekly_used": 0.0}}))
    elif tool == "polaris.bright_lines":
        print(json.dumps({"tool": tool, "result": {"count": 20}}))
    elif tool == "polaris.health":
        print(json.dumps({"tool": tool, "result": {"ok": True}}))
    else:
        print(json.dumps({"tool": tool, "error": f"unknown tool {tool}"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
