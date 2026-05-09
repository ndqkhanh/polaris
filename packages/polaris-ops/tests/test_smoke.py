"""Phase 0 smoke test: polaris_ops imports."""
from __future__ import annotations


def test_ara_ops_imports() -> None:
    import polaris_ops

    assert polaris_ops.__version__ == "0.1.0"
