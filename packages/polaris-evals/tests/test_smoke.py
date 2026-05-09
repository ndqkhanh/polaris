"""Phase 0 smoke test: polaris_evals imports."""
from __future__ import annotations


def test_ara_evals_imports() -> None:
    import polaris_evals

    assert polaris_evals.__version__ == "0.1.0"
