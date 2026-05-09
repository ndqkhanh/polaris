"""Phase 0 smoke test: polaris_core imports and exposes a version."""
from __future__ import annotations


def test_ara_core_imports() -> None:
    import polaris_core

    assert polaris_core.__version__ == "0.1.0"
