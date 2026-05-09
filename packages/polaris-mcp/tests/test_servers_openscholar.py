"""OpenScholar source server tests (v2.2 P30)."""
from __future__ import annotations

import json

from polaris_mcp.servers.openscholar import (
    OPENSCHOLAR_DEFAULT_ENDPOINT,
    OpenScholarServer,
    Passage,
    is_open_licence,
    resolve_passage_tier,
)

from .conftest import FakeTransport


def _passage_row(*, doi: str = "10.1/x", venue: str = "PubMed",
                 licence: str = "cc-by", text: str = "Body text",
                 passage_id: str = "p1") -> dict:
    return {
        "doi": doi,
        "passage_id": passage_id,
        "passage_offset": 0,
        "text": text,
        "title": "Sample Paper",
        "venue": venue,
        "licence": licence,
        "source_url": f"https://pubmed.ncbi.nlm.nih.gov/{doi}",
    }


def _server(*, body: bytes) -> tuple[OpenScholarServer, FakeTransport]:
    fake = FakeTransport()
    fake.add("open-scholar.allen.ai", body)
    return OpenScholarServer(transport=fake), fake


# --- helpers ---------------------------------------------------------------


def test_resolve_passage_tier_t1_for_pubmed_venue() -> None:
    assert resolve_passage_tier(venue="PubMed Central") == "T1-PEER-REVIEWED"


def test_resolve_passage_tier_t1_for_top_conference() -> None:
    assert resolve_passage_tier(venue="NeurIPS 2026") == "T1-PEER-REVIEWED"


def test_resolve_passage_tier_t2_for_biorxiv() -> None:
    assert resolve_passage_tier(venue="bioRxiv preprint") == "T2-PREPRINT"


def test_resolve_passage_tier_default_t2() -> None:
    assert resolve_passage_tier(venue="Random Blog") == "T2-PREPRINT"


def test_is_open_licence_admits_creative_commons() -> None:
    assert is_open_licence("cc-by")
    assert is_open_licence("cc-by-nc")
    assert is_open_licence("CC0")
    assert is_open_licence("public-domain")
    assert is_open_licence("open-access")


def test_is_open_licence_refuses_closed_or_unknown() -> None:
    assert not is_open_licence("")
    assert not is_open_licence("all-rights-reserved")
    assert not is_open_licence("publisher-only")


# --- search / paper / passages ---------------------------------------------


def test_search_parses_passages() -> None:
    body = json.dumps({"passages": [_passage_row(passage_id="p1"), _passage_row(passage_id="p2")]}).encode()
    server, _ = _server(body=body)
    out = server.search("transformer attention", limit=10)
    assert len(out) == 2
    assert out[0].passage_id == "p1"
    assert out[0].canonical_id.startswith("doi:")
    assert out[0].trust_tier == "T1-PEER-REVIEWED"


def test_search_filters_closed_access_via_BL_OPENSCHOLAR_LICENCE() -> None:
    body = json.dumps({"passages": [
        _passage_row(passage_id="p1", licence="cc-by"),
        _passage_row(passage_id="p2", licence="all-rights-reserved"),
    ]}).encode()
    server, _ = _server(body=body)
    out = server.search("query", limit=10)
    assert {p.passage_id for p in out} == {"p1"}


def test_search_returns_empty_on_blank_query() -> None:
    server, fake = _server(body=b"{}")
    assert server.search("   ") == []
    assert fake.calls == []


def test_paper_parses_work_record() -> None:
    body = json.dumps({
        "doi": "10.1/x", "title": "Sample", "authors": ["A", "B"],
        "year": 2026, "venue": "NeurIPS",
    }).encode()
    server, _ = _server(body=body)
    work = server.paper("doi:10.1/x")
    assert work is not None
    assert work.title == "Sample"
    assert work.year == 2026
    assert work.source_kind == "openscholar"


def test_passages_endpoint_uses_paper_id_path() -> None:
    body = json.dumps({"passages": [_passage_row()]}).encode()
    server, fake = _server(body=body)
    out = server.passages("doi:10.1/x", limit=5)
    assert len(out) == 1
    # The fake transport records the URL it was called with;
    # verify the endpoint shape.
    assert any("paper/doi:10.1/x/passages" in url for url, _ in fake.calls)


def test_search_handles_non_200_gracefully() -> None:
    fake = FakeTransport()
    fake.add("open-scholar.allen.ai", b"oops", status=500, content_type="text/plain")
    server = OpenScholarServer(transport=fake)
    assert server.search("anything") == []


def test_search_handles_malformed_json() -> None:
    fake = FakeTransport()
    fake.add("open-scholar.allen.ai", b"not-json", status=200, content_type="application/json")
    server = OpenScholarServer(transport=fake)
    assert server.search("anything") == []


def test_default_endpoint_is_overridable() -> None:
    body = json.dumps({"passages": []}).encode()
    fake = FakeTransport()
    fake.add("local-mirror", body)
    server = OpenScholarServer(transport=fake, endpoint="https://local-mirror/v1")
    server.search("q")
    assert any("local-mirror" in url for url, _ in fake.calls)


def test_api_token_added_to_authorization_header() -> None:
    """When set, the bearer token is sent on every request."""
    captured: list[dict[str, str] | None] = []

    class _CapturingFake(FakeTransport):
        def get(self, url, *, params=None, headers=None, timeout=30.0):    # noqa: ARG002
            captured.append(dict(headers) if headers else {})
            return super().get(url, params=params, headers=headers, timeout=timeout)

    fake = _CapturingFake()
    fake.add("open-scholar.allen.ai", b"{}")
    server = OpenScholarServer(transport=fake, api_token="hf_TEST")
    server.search("q")
    assert captured and captured[0].get("Authorization") == "Bearer hf_TEST"


def test_default_endpoint_constant_is_v1() -> None:
    assert OPENSCHOLAR_DEFAULT_ENDPOINT.endswith("/v1")
