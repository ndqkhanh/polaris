"""Draft-diffusion writer tests (v2.3 P35)."""
from __future__ import annotations

from polaris_skills.writing.draft_diffusion import (
    DraftDiffusion,
    UncertainSpan,
    detect_uncertain_spans,
)


def test_uncertainty_detector_finds_hedge_markers() -> None:
    draft = "Result is clear.\nFurther work is needed.\nUnknown impact [?]\n"
    spans = detect_uncertain_spans(draft)
    assert len(spans) == 2     # lines 1 and 2; line 0 ("Result is clear") has no hedge
    assert spans[0].line_index == 1
    assert spans[1].line_index == 2


def test_uncertainty_detector_returns_empty_on_clean_draft() -> None:
    assert detect_uncertain_spans("a definitive statement.\n") == []


def test_diffusion_converges_when_all_spans_resolved() -> None:
    def synth(span: UncertainSpan) -> str:
        # Replace the uncertain line with a definitive statement.
        # Must not include hedge markers, or the next iteration
        # would re-flag the same span.
        return "B is now confirmed by the new evidence."

    def gate(_s: UncertainSpan, _t: str):
        return True, None, "ok"

    writer = DraftDiffusion(synthesise=synth, gate=gate, max_iterations=5)
    initial = "Result A.\nFurther work is needed on B.\n"
    result = writer.run(initial)
    assert result.converged
    assert result.applied == 1
    assert result.rejected == 0
    assert "Further work" not in result.final_draft


def test_diffusion_rejected_patch_does_not_mutate_draft() -> None:
    def synth(_s: UncertainSpan) -> str:
        return "unsupported new text"

    def gate(_s: UncertainSpan, _t: str):
        return False, "BL-DRAFT-PATCH-GATE", "rejected"

    writer = DraftDiffusion(synthesise=synth, gate=gate, max_iterations=3)
    initial = "Further work is needed."
    result = writer.run(initial)
    assert not result.converged
    assert result.applied == 0
    assert result.rejected >= 1
    # Draft is unchanged.
    assert "Further work" in result.final_draft
    # The bright-line code is recorded on every rejected patch.
    rejected_patches = [p for p in result.patches if not p.accepted]
    assert all(p.bright_line == "BL-DRAFT-PATCH-GATE" for p in rejected_patches)


def test_diffusion_partial_accept_progresses() -> None:
    accepted_spans: list[str] = []

    def synth(span: UncertainSpan) -> str:
        return f"OK on {span.text[:20]}"

    def gate(span: UncertainSpan, _t: str):
        # Accept only the first one, reject the rest.
        if not accepted_spans:
            accepted_spans.append(span.span_id)
            return True, None, "ok"
        return False, "BL-DRAFT-PATCH-GATE", "no"

    writer = DraftDiffusion(synthesise=synth, gate=gate, max_iterations=5)
    initial = "TBD line 1.\nTBD line 2.\n"
    result = writer.run(initial)
    assert result.applied == 1
    assert result.rejected >= 1


def test_diffusion_respects_max_iterations() -> None:
    def synth(_s: UncertainSpan) -> str:
        return "still TBD"      # patches are admitted but keep being uncertain

    def gate(_s: UncertainSpan, _t: str):
        return True, None, "ok"

    writer = DraftDiffusion(synthesise=synth, gate=gate, max_iterations=3)
    result = writer.run("TBD line 1.\nTBD line 2.\n")
    assert result.iterations <= 3
