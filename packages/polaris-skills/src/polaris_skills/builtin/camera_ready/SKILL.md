---
name: "camera-ready"
description: "Ship the camera-ready / paper-of-record version. Bright-lined under BL-CAMERA-READY-SHIP."
version: "0.1.0"
when_to_use: "After every reviewer comment is closed and the venue's camera-ready window opens."
requires_evidence: true
tools_module: "tools"
bright_lines: ["BL-CAMERA-READY-SHIP"]
---

# camera-ready

`ship_camera_ready(slug, venue, doi, signoff_authors)` is the final
ship step. The bridge classifies it as `CAMERA_READY_SHIP` and the
bright-line `BL-CAMERA-READY-SHIP` always escalates.

The skill expects every author in `signoff_authors` to be present in
the venue's author list and pre-emptively writes the DOI back into
the program's `polaris-config.json` for downstream `track-impact`.
