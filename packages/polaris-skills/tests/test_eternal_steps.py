"""P22.1 follow-through — phase() journaling + replay tests."""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from harness_eternal.restate import LocalRuntime, register, workflow

from polaris_skills.eternal_steps import (
    loop_outcome_phase,
    phase,
    phase_with_serializer,
)


# ---------------------------------------------------------------------------
# Outside-context: pass-through
# ---------------------------------------------------------------------------


def test_phase_outside_eternal_context_is_passthrough():
    calls = {"n": 0}

    def fn():
        calls["n"] += 1
        return "ok"

    assert phase("foo", fn) == "ok"
    assert phase("foo", fn) == "ok"
    # No journal → fn is called every time.
    assert calls["n"] == 2


# ---------------------------------------------------------------------------
# Inside-context: journal + replay
# ---------------------------------------------------------------------------


def test_phase_inside_workflow_journals_and_replays(tmp_path: Path):
    runtime = LocalRuntime(tmp_path / "rt")
    review_calls = {"n": 0}
    cam_calls = {"n": 0}

    def review_fn():
        review_calls["n"] += 1
        return {"outcome": "review-done", "iters": 3}

    def cam_fn():
        cam_calls["n"] += 1
        return {"outcome": "cam-done", "iters": 5}

    @workflow(name="t.workflow")
    async def wf(ctx):
        return await asyncio.to_thread(_inner, review_fn, cam_fn)

    def _inner(review_fn, cam_fn):
        review = phase("review", review_fn)
        cam = phase("camera_ready", cam_fn)
        return [review, cam]

    register(runtime, wf, name="t.workflow")

    # First invocation runs both phases.
    out1 = asyncio.run(runtime.invoke("t.workflow", invocation_id="inv-A"))
    assert review_calls["n"] == 1
    assert cam_calls["n"] == 1
    assert out1[0]["outcome"] == "review-done"
    assert out1[1]["outcome"] == "cam-done"

    # Re-invoke with the same id → both phases replay from journal.
    out2 = asyncio.run(runtime.invoke("t.workflow", invocation_id="inv-A"))
    assert review_calls["n"] == 1  # not re-run
    assert cam_calls["n"] == 1     # not re-run
    assert out2 == out1


def test_phase_resumes_from_first_un_recorded_phase(tmp_path: Path):
    runtime = LocalRuntime(tmp_path / "rt")
    review_calls = {"n": 0}
    cam_calls = {"n": 0}
    arc_calls = {"n": 0}
    raise_in_cam = {"flag": True}

    def review_fn():
        review_calls["n"] += 1
        return "review-out"

    def cam_fn():
        cam_calls["n"] += 1
        if raise_in_cam["flag"]:
            raise RuntimeError("camera-ready boom")
        return "cam-out"

    def arc_fn():
        arc_calls["n"] += 1
        return "arc-out"

    @workflow(name="t.three_phases")
    async def wf(ctx):
        return await asyncio.to_thread(_run_three)

    def _run_three():
        a = phase("review", review_fn)
        b = phase("camera_ready", cam_fn)
        c = phase("archive", arc_fn)
        return [a, b, c]

    register(runtime, wf, name="t.three_phases")
    inv_id = "t.three_phases:fixed"

    # First invocation — review completes, camera_ready raises, archive
    # never runs.
    with pytest.raises(RuntimeError, match="camera-ready boom"):
        asyncio.run(runtime.invoke("t.three_phases", invocation_id=inv_id))
    assert review_calls["n"] == 1
    assert cam_calls["n"] == 1
    assert arc_calls["n"] == 0

    # Flip the flag and re-invoke — review must NOT re-run; camera_ready
    # must re-run; archive must run.
    raise_in_cam["flag"] = False
    out = asyncio.run(runtime.invoke("t.three_phases", invocation_id=inv_id))
    assert review_calls["n"] == 1   # journal returned recorded result
    assert cam_calls["n"] == 2      # re-ran (previous attempt failed)
    assert arc_calls["n"] == 1      # ran for the first time
    assert out == ["review-out", "cam-out", "arc-out"]


def test_phase_with_serializer_round_trips_dataclasses(tmp_path: Path):
    """The serializer/deserializer pair must round-trip user types."""
    from dataclasses import dataclass

    @dataclass
    class Result:
        text: str
        n: int

    runtime = LocalRuntime(tmp_path / "rt")

    @workflow(name="t.dataclass")
    async def wf(ctx):
        return await asyncio.to_thread(_inner)

    def _inner():
        return phase_with_serializer(
            "phase",
            lambda: Result(text="hi", n=42),
            serialize=lambda r: {"text": r.text, "n": r.n},
            deserialize=lambda d: Result(**d),
        )

    register(runtime, wf, name="t.dataclass")

    out1 = asyncio.run(runtime.invoke("t.dataclass", invocation_id="inv"))
    assert isinstance(out1, Result)
    assert out1 == Result(text="hi", n=42)

    # Replay returns a freshly-constructed dataclass via the deserializer.
    out2 = asyncio.run(runtime.invoke("t.dataclass", invocation_id="inv"))
    assert isinstance(out2, Result)
    assert out2 == out1


def test_loop_outcome_phase_round_trip(tmp_path: Path):
    """Specialised wrapper rebuilds a real LoopOutcome on replay."""
    from polaris_core.loop import LoopOutcome

    runtime = LocalRuntime(tmp_path / "rt")
    seen: list[LoopOutcome] = []

    @workflow(name="t.loop_outcome")
    async def wf(ctx):
        return await asyncio.to_thread(_inner)

    def _inner():
        outcome = loop_outcome_phase(
            "step",
            lambda: LoopOutcome(
                final_text="done",
                iterations=4,
                tool_calls_made=2,
                halted_reason="model_finished",
            ),
        )
        seen.append(outcome)
        return outcome.final_text

    register(runtime, wf, name="t.loop_outcome")

    asyncio.run(runtime.invoke("t.loop_outcome", invocation_id="inv1"))
    asyncio.run(runtime.invoke("t.loop_outcome", invocation_id="inv1"))
    assert all(isinstance(o, LoopOutcome) for o in seen)
    assert seen[0].final_text == "done"
    assert seen[0].iterations == 4
    # Both invocations got a LoopOutcome; the second came from the journal.
    assert seen[0] == seen[1]
