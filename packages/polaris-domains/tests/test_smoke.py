"""Phase 0 smoke test: polaris_domains imports."""
from __future__ import annotations


def test_ara_domains_imports() -> None:
    import polaris_domains

    assert polaris_domains.__version__ == "0.1.0"
