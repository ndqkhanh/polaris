---
name: "archive-program"
description: "Snapshot a finished program directory to a long-term archive location."
version: "0.1.0"
when_to_use: "After camera-ready ship, to freeze the program's final state."
requires_evidence: false
tools_module: "tools"
bright_lines: []
---

# archive-program

`archive_program(target_dir)` copies the program directory to
`target_dir` and writes a manifest (`archive-manifest.json`) listing
every file + its SHA-256. The original program directory is left
untouched.
