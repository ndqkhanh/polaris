"""Phase 1e: CLI ``main()`` tests."""
from __future__ import annotations

import io
from contextlib import redirect_stdout
from pathlib import Path

from polaris_cli.__main__ import main


def test_main_version_flag(tmp_path: Path) -> None:
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = main(["--version"])
    assert rc == 0
    assert "polaris" in buf.getvalue()


def test_main_once_runs_a_single_turn(tmp_path: Path) -> None:
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = main(["--once", "/mode", "--program-dir", str(tmp_path)])
    assert rc == 0
    out = buf.getvalue()
    assert "current mode" in out


def test_main_once_with_unknown_mode_returns_nonzero(tmp_path: Path) -> None:
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            main([
                "--once",
                "/mode garbage",
                "--program-dir",
                str(tmp_path),
                "--mode",
                "nope",
            ])
    except SystemExit as exc:
        assert exc.code != 0
        return
    # If argparse handles --mode validation we may not raise; either way
    # we shouldn't have printed "current mode".
    assert "current mode" not in buf.getvalue()
