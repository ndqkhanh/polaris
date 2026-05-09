"""apply_trust_label classifier tests."""
from __future__ import annotations

from polaris_core.memory import Evidence
from polaris_trust import RetractionWatchDB, TrustTier, apply_trust_label
from polaris_trust.replication import ReplicationLink, ReplicationTracker
from polaris_trust.retractions import RetractionRecord


def _ev(**kwargs) -> Evidence:
    base = dict(kind="paper", locator="x", hash="h", captured_ts=1.0)
    base.update(kwargs)
    return Evidence(**base)


def test_retracted_doi_red(tmp_path) -> None:
    db = RetractionWatchDB(tmp_path / "rw.jsonl")
    db.add(RetractionRecord(doi="10.1/bad"))
    e = _ev(source_kind="crossref", source_id="10.1/bad", locator="doi:10.1/bad")
    out = apply_trust_label(e, retractions=db)
    assert out.trust_tier == TrustTier.RED_RETRACTED.value


def test_arxiv_without_replication_t2() -> None:
    e = _ev(source_kind="arxiv", source_id="2306.0001", locator="https://arxiv.org/abs/2306.0001v1")
    out = apply_trust_label(e)
    assert out.trust_tier == TrustTier.T2_PREPRINT.value


def test_arxiv_with_replication_t1_verified() -> None:
    rep = ReplicationTracker()
    rep.links.append(ReplicationLink(original_doi="10.48550/arXiv.2306.1", replicating_doi="10.2/y"))
    e = _ev(source_kind="arxiv", locator="doi:10.48550/arXiv.2306.1")
    out = apply_trust_label(e, replication=rep)
    assert out.trust_tier == TrustTier.T1_PREPRINT_VERIFIED.value


def test_crossref_t1_peer_reviewed() -> None:
    e = _ev(source_kind="crossref", source_id="10.1145/abc")
    out = apply_trust_label(e)
    assert out.trust_tier == TrustTier.T1_PEER_REVIEWED.value


def test_github_t2_code_release() -> None:
    e = _ev(source_kind="github", source_id="org/repo")
    out = apply_trust_label(e)
    assert out.trust_tier == TrustTier.T2_CODE_RELEASE.value


def test_web_search_t3() -> None:
    e = _ev(source_kind="web_search", source_id="https://blog.example/x")
    out = apply_trust_label(e)
    assert out.trust_tier == TrustTier.T3_CLAIM_WITHOUT_EVIDENCE.value


def test_override_wins() -> None:
    e = _ev(source_kind="crossref")
    out = apply_trust_label(e, override=TrustTier.RED_PREDATORY)
    assert out.trust_tier == TrustTier.RED_PREDATORY.value


def test_unknown_source_stays_legacy() -> None:
    e = _ev(source_kind="weird-kind")
    out = apply_trust_label(e)
    assert out.trust_tier == TrustTier.LEGACY.value
