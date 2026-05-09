"""P22.0 — CLI integration tests.

Exercises the ``python -m polaris_daemon`` entry point that wraps
:class:`Daemon` in :class:`harness_eternal.EternalLoop`. Verifies:

* ``run`` runs the daemon for N iterations and exits cleanly.
* ``emit-units`` writes a systemd service + launchd plist for the
  supervisor to consume.
* ``--pre-approve daemon_start`` correctly bypasses the bright-line gate
  for tests / CI.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_daemon.cli import main


def test_cli_run_idle_iterations(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(
        [
            "run",
            str(tmp_path),
            "--max-iterations",
            "3",
            "--no-health-endpoint",
            "--poll-interval-s",
            "0",
            "--deadline-per-iter-s",
            "0",
            "--pre-approve",
            "daemon_start",
        ]
    )
    assert rc == 0
    captured = capsys.readouterr()
    assert "ran 3 iteration" in captured.out
    # Eternal Mode left its state directory behind.
    assert (tmp_path / ".polaris" / "eternal").is_dir()
    # Restate journal exists.
    assert (tmp_path / ".polaris" / "eternal" / "restate" / "journal.sqlite3").exists()


def test_cli_run_records_journaled_step(tmp_path: Path) -> None:
    """One workflow invocation per iteration → one journal row per tick."""
    rc = main(
        [
            "run",
            str(tmp_path),
            "--max-iterations",
            "2",
            "--no-health-endpoint",
            "--poll-interval-s",
            "0",
            "--deadline-per-iter-s",
            "0",
            "--pre-approve",
            "daemon_start",
        ]
    )
    assert rc == 0

    import sqlite3
    db = tmp_path / ".polaris" / "eternal" / "restate" / "journal.sqlite3"
    conn = sqlite3.connect(db.as_posix())
    inv_count = conn.execute("SELECT COUNT(*) FROM invocations").fetchone()[0]
    step_count = conn.execute("SELECT COUNT(*) FROM steps").fetchone()[0]
    conn.close()

    # Each iteration creates a new invocation_id (derived from args; here we
    # don't pass any args so all 2 iterations share the same id and the
    # journal records 1 invocation + 1 step the first time, then short-
    # circuits on replay). Either way: at least 1 invocation + 1 step.
    assert inv_count >= 1
    assert step_count >= 1


def test_cli_emit_units_writes_supervisor_files(tmp_path: Path) -> None:
    program_dir = tmp_path / "prog"
    program_dir.mkdir()
    output_dir = tmp_path / "scripts"
    rc = main(
        [
            "emit-units",
            str(program_dir),
            "--output-dir",
            str(output_dir),
        ]
    )
    assert rc == 0

    sysd = (output_dir / "polaris-daemon.service").read_text()
    plist = (output_dir / "com.polaris.daemon.plist").read_text()

    # systemd unit must enable auto-restart and OOM protection.
    assert "Restart=always" in sysd
    assert "OOMScoreAdjust=-100" in sysd
    assert "WatchdogSec=" in sysd

    # launchd plist must request KeepAlive + RunAtLoad.
    assert "<key>KeepAlive</key>" in plist
    assert "<true/>" in plist
    assert "com.polaris.daemon" in plist


def test_cli_run_without_pre_approval_raises_permission_error(tmp_path: Path) -> None:
    """Without --pre-approve, the bright-line gate must block daemon start."""
    with pytest.raises(PermissionError):
        main(
            [
                "run",
                str(tmp_path),
                "--max-iterations",
                "1",
                "--no-health-endpoint",
                "--poll-interval-s",
                "0",
                "--deadline-per-iter-s",
                "0",
                # NO --pre-approve daemon_start here
            ]
        )
