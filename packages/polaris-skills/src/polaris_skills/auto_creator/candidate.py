"""Candidate skill construction.

Given a :class:`ToolPattern`, build a candidate SKILL.md + tools
recipe. The candidate is held in memory until promotion (bright-lined).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .detector import ToolPattern

_FRONTMATTER_TEMPLATE = """\
---
name: "{name}"
description: "{description}"
version: "0.1.0"
when_to_use: "Detected by polaris_skills.auto_creator from a repeating tool pattern."
requires_evidence: true
tools_module: "tools"
bright_lines: []
---
"""


_BODY_TEMPLATE = """\
# {name} (auto-proposed)

This skill was proposed by Polaris's auto-creator on the basis of a
repeating tool sequence:

{tool_list}

## Steps

{step_list}

> **NOTE:** auto-created skills MUST be approved via
> ``promote_candidate`` (bright-line ``BL-PROMOTE-SKILL``) before
> they are added to the global skill registry.
"""


@dataclass
class CandidateSkill:
    """One auto-proposed skill awaiting human review."""

    name: str
    description: str
    pattern: ToolPattern
    skill_md: str
    tools_summary: tuple[str, ...] = field(default_factory=tuple)


def _safe_slug(tool: str) -> str:
    return tool.replace("_", "-")


def propose_candidate(
    pattern: ToolPattern,
    *,
    name_prefix: str = "auto",
) -> CandidateSkill:
    """Render a candidate skill from a detected pattern."""
    if len(pattern.tools) < 2:
        raise ValueError("propose_candidate: pattern must have ≥ 2 tools")
    short = "-".join(_safe_slug(t)[:8] for t in pattern.tools[:3])
    name = f"{name_prefix}-{short}"
    description = (
        f"Auto-proposed skill that runs the {len(pattern.tools)}-step "
        f"sequence {' → '.join(pattern.tools)}."
    )
    tool_list = "\n".join(f"- `{t}`" for t in pattern.tools)
    padded_args = pattern.sample_arguments + ({},) * len(pattern.tools)
    step_lines: list[str] = []
    for i, tool in enumerate(pattern.tools):
        args = padded_args[i] if i < len(padded_args) else {}
        step_lines.append(f"{i + 1}. Call `{tool}` with arguments shaped like `{args}`.")
    step_list = "\n".join(step_lines)
    skill_md = (
        _FRONTMATTER_TEMPLATE.format(name=name, description=description)
        + "\n"
        + _BODY_TEMPLATE.format(
            name=name, tool_list=tool_list, step_list=step_list
        )
    )
    return CandidateSkill(
        name=name,
        description=description,
        pattern=pattern,
        skill_md=skill_md,
        tools_summary=pattern.tools,
    )


__all__ = ["CandidateSkill", "propose_candidate"]
