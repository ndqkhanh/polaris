"""Phase 0 smoke test: polaris_daemon imports."""
from __future__ import annotations


def test_ara_daemon_imports() -> None:
    import polaris_daemon

    assert polaris_daemon.__version__ == "0.1.0"
