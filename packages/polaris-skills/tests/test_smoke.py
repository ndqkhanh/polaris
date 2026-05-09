"""Phase 0 smoke test: polaris_skills imports."""
from __future__ import annotations


def test_ara_skills_imports() -> None:
    import polaris_skills

    assert polaris_skills.__version__ == "0.1.0"
