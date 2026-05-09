"""Smoke test: polaris_mcp imports cleanly and exposes the P21 surface."""
from __future__ import annotations


def test_polaris_mcp_imports() -> None:
    import polaris_mcp

    # P21 (v2.1) bumped this to 0.2.0; the federation surface is exposed.
    assert polaris_mcp.__version__ == "0.2.0"
    assert polaris_mcp.SourceRouter is not None
    assert polaris_mcp.SourceRegistry is not None
    assert polaris_mcp.HashAddressedCache is not None
    assert polaris_mcp.CircuitBreaker is not None
    assert polaris_mcp.Work is not None
    assert "arxiv" in polaris_mcp.SOURCE_KINDS
