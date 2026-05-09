"""TTD-DR draft-diffusion writer (v2.3 P35).

[Test-Time Diffusion Deep Researcher (arXiv 2507.16075)](https://arxiv.org/abs/2507.16075)
treats the report draft as the *canonical state* and runs a denoising
loop: identify what's still uncertain in the draft → generate sub-
queries → RAG-synthesize answers → patch the draft. ClaimGate fires
*per patch* (BL-DRAFT-PATCH-GATE), not just at finalize, so any
mutation that fails the v2.2 three-gate AND is dropped without
touching the canonical draft.

The default uncertainty detector is dependency-free: a span is flagged
as uncertain when it contains hedge markers (``unclear``, ``possibly``,
``it remains``, ``further work``) or a sentence ends with ``[?]``.
LLM-backed implementations override ``detect_uncertain_spans``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Optional, Tuple


_BRIGHT_LINE_PATCH: str = "BL-DRAFT-PATCH-GATE"

_UNCERTAINTY_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bunclear\b", re.IGNORECASE),
    re.compile(r"\bpossibly\b", re.IGNORECASE),
    re.compile(r"\bit remains\b", re.IGNORECASE),
    re.compile(r"\bfurther work\b", re.IGNORECASE),
    re.compile(r"\bunknown\b", re.IGNORECASE),
    re.compile(r"\[\?\]"),
    re.compile(r"\bTBD\b"),
)


@dataclass(frozen=True)
class UncertainSpan:
    """One span the writer should patch."""

    span_id: str
    text: str
    line_index: int


@dataclass(frozen=True)
class PatchAttempt:
    """One patch the writer attempted."""

    span_id: str
    new_text: str
    accepted: bool
    bright_line: str | None = None
    reason: str = ""


# Caller-supplied dependency types.
PatchSynthesiser = Callable[[UncertainSpan], str]
PatchGate = Callable[[UncertainSpan, str], Tuple[bool, Optional[str], str]]
# PatchGate returns (ok, bright_line, reason) — caller wraps gate_chain.


def detect_uncertain_spans(draft: str) -> list[UncertainSpan]:
    """Default uncertainty detector — line-level hedge-marker scan."""
    out: list[UncertainSpan] = []
    for i, raw in enumerate(draft.splitlines()):
        line = raw.strip()
        if not line:
            continue
        if any(p.search(line) for p in _UNCERTAINTY_PATTERNS):
            out.append(UncertainSpan(span_id=f"span-{i}", text=line, line_index=i))
    return out


@dataclass
class DiffusionResult:
    """Outcome of a ``DraftDiffusion.run`` call."""

    final_draft: str
    iterations: int = 0
    patches: list[PatchAttempt] = field(default_factory=list)
    converged: bool = False

    @property
    def applied(self) -> int:
        return sum(1 for p in self.patches if p.accepted)

    @property
    def rejected(self) -> int:
        return sum(1 for p in self.patches if not p.accepted)


@dataclass
class DraftDiffusion:
    """Diffusion-style writer with per-patch ClaimGate fires."""

    synthesise: PatchSynthesiser
    gate: PatchGate
    max_iterations: int = 10

    def run(self, initial_draft: str) -> DiffusionResult:
        draft = initial_draft
        result = DiffusionResult(final_draft=draft)
        for iteration in range(1, self.max_iterations + 1):
            spans = self.detect_uncertain_spans(draft)
            if not spans:
                result.converged = True
                result.iterations = iteration - 1
                result.final_draft = draft
                return result
            applied_any = False
            for span in spans:
                new_text = self.synthesise(span)
                ok, bright_line, reason = self.gate(span, new_text)
                attempt = PatchAttempt(
                    span_id=span.span_id,
                    new_text=new_text,
                    accepted=ok,
                    bright_line=bright_line,
                    reason=reason,
                )
                result.patches.append(attempt)
                if ok:
                    draft = _apply_patch(draft, span, new_text)
                    applied_any = True
            result.iterations = iteration
            if not applied_any:
                # Every uncertain span was rejected by the gate; no
                # progress possible. Don't loop forever — converged
                # means "no work left", not "draft is good".
                break
        result.final_draft = draft
        return result

    # --- subclass hook -------------------------------------------------

    def detect_uncertain_spans(self, draft: str) -> list[UncertainSpan]:
        return detect_uncertain_spans(draft)


def _apply_patch(draft: str, span: UncertainSpan, new_text: str) -> str:
    lines = draft.splitlines(keepends=False)
    if span.line_index < 0 or span.line_index >= len(lines):
        return draft
    lines[span.line_index] = new_text
    return "\n".join(lines)


__all__ = [
    "DiffusionResult",
    "DraftDiffusion",
    "PatchAttempt",
    "PatchGate",
    "PatchSynthesiser",
    "UncertainSpan",
    "detect_uncertain_spans",
]
