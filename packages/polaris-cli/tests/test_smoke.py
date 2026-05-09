"""Phase 0 smoke test: polaris_cli imports and the entrypoint runs."""
from __future__ import annotations

import io
from contextlib import redirect_stdout


def test_ara_cli_imports() -> None:
    import polaris_cli

    assert polaris_cli.__version__ == "0.1.0"


def test_ara_cli_main_prints_version() -> None:
    from polaris_cli.__main__ import main

    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = main(["--version"])
    assert rc == 0
    assert "polaris" in buf.getvalue()
    assert "0.1.0" in buf.getvalue()
