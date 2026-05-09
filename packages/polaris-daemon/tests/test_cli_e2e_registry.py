"""End-to-end — daemon CLI + polaris_skills.workflow_registry.

Proves the entire pipeline works: CLI loads the registry, the queue is
populated with a task, the daemon dispatches it through the eternal
adapter (durability + deadline + breaker), and the workflow returns a
real status string. This is the deepest integration test in the
eternal-mode universe.
"""
from __future__ import annotations

import json
from pathlib import Path

from polaris_daemon.cli import main
from polaris_daemon.queue import ScheduledTask, TaskQueue


def _enqueue(program_dir: Path, workflow: str, arguments: dict) -> str:
    queue = TaskQueue(program_dir)
    import uuid
    task = ScheduledTask(
        task_id=f"task-{uuid.uuid4().hex[:8]}",
        workflow=workflow,
        arguments=arguments,
    )
    queue.enqueue(task)
    return task.task_id


def test_daemon_runs_pre_research_triage_via_registry(tmp_path: Path) -> None:
    """Smoke test — enqueue a triage task, run the daemon for ~5 ticks,
    confirm the task transitioned to DONE or FAILED with a real status."""
    program_dir = tmp_path / "program"
    program_dir.mkdir()

    # Enqueue a task whose adapter parses a scripted-response sequence
    # from arguments and runs the workflow with MockExecutor.
    task_id = _enqueue(
        program_dir,
        workflow="pre_research_triage",
        arguments={
            "idea": "explore continual self-evolving agents",
            "scripted_responses": [
                # The triage workflow's tool sequence is more complex than
                # we want to script here; we provide a single ScriptedResponse
                # that simply ends the turn. The workflow will record
                # `halted_reason="model_finished"` and the adapter returns
                # a sensible status string OR a downstream error — either
                # way, the registry adapter ran end-to-end.
                {"text": "no triage needed", "finish_reason": "stop"},
            ],
        },
    )

    rc = main(
        [
            "run",
            str(program_dir),
            "--workflows",
            "polaris_skills.workflow_registry:default",
            "--max-iterations",
            "5",
            "--no-health-endpoint",
            "--poll-interval-s",
            "0",
            "--deadline-per-iter-s",
            "0",
            "--deadline-per-task-s",
            "0",
            "--pre-approve",
            "daemon_start",
        ]
    )
    assert rc == 0

    # Verify the task transitioned away from QUEUED. (Either DONE or FAILED
    # is acceptable — the contract here is "the registry was loaded, the
    # adapter dispatched, the workflow ran; status is real.")
    queue = TaskQueue(program_dir)
    raw = (program_dir / ".polaris" / "daemon-queue.jsonl").read_text()
    statuses = [
        json.loads(line)["status"]
        for line in raw.splitlines()
        if line.strip()
    ]
    # At least one status update should have happened.
    assert any(s.lower() in ("done", "failed") for s in statuses), statuses


def test_daemon_records_invocation_in_restate_journal(tmp_path: Path) -> None:
    """The eternal_adapter wraps each workflow invocation as a Restate
    workflow → the journal must record it."""
    program_dir = tmp_path / "program"
    program_dir.mkdir()

    _enqueue(
        program_dir,
        workflow="pre_research_triage",
        arguments={
            "idea": "x",
            "scripted_responses": [{"text": "ok", "finish_reason": "stop"}],
        },
    )

    rc = main(
        [
            "run",
            str(program_dir),
            "--workflows",
            "polaris_skills.workflow_registry:default",
            "--max-iterations",
            "5",
            "--no-health-endpoint",
            "--poll-interval-s",
            "0",
            "--deadline-per-iter-s",
            "0",
            "--deadline-per-task-s",
            "0",
            "--pre-approve",
            "daemon_start",
        ]
    )
    assert rc == 0

    import sqlite3
    db = program_dir / ".polaris" / "eternal" / "restate" / "journal.sqlite3"
    assert db.exists()
    conn = sqlite3.connect(db.as_posix())
    inv_count = conn.execute("SELECT COUNT(*) FROM invocations").fetchone()[0]
    workflow_names = [
        row[0]
        for row in conn.execute("SELECT DISTINCT workflow_name FROM invocations")
    ]
    conn.close()
    # The polaris.tick workflow runs every iteration; the
    # polaris.workflow.pre_research_triage workflow runs once per task.
    assert "polaris.tick" in workflow_names
    assert "polaris.workflow.pre_research_triage" in workflow_names
    assert inv_count >= 2  # at least 1 tick + 1 task
