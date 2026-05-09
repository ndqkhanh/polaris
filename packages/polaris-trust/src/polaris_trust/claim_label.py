"""Trust labeller — promote an :class:`Evidence` row to its tier.

The labelling is structural: it looks at ``source_kind``, optional
``doi`` derived from the locator, the retraction DB, the authority
signals, and the replication tracker. No LLM, no prompt — pure code.

If a downstream system has additional signals (e.g. a Beall-list
overlay) it can compose them outside this function and pass a
pre-computed verdict in ``override``.
"""
from __future__ import annotations

from polaris_core.memory import Evidence

from .authority import AuthoritySignals
from .replication import ReplicationTracker
from .retractions import RetractionWatchDB
from .tiers import TrustTier


def apply_trust_label(
    evidence: Evidence,
    *,
    retractions: RetractionWatchDB | None = None,
    authority: AuthoritySignals | None = None,
    replication: ReplicationTracker | None = None,
    override: TrustTier | None = None,
) -> Evidence:
    """Return a new :class:`Evidence` with ``trust_tier`` populated.

    Decision tree (top to bottom; first hit wins):

    1. ``override`` — caller-supplied verdict, used for tests / manual
       labelling.
    2. Retraction DB hit on the row's DOI → ``RED_RETRACTED``.
    3. Source kind in the discussion set (web search / RSS) →
       ``T3_DISCUSSION``.
    4. ``arxiv`` / ``biorxiv`` / preprint kinds with a verified
       replication present → ``T1_PREPRINT_VERIFIED``.
    5. ``arxiv`` / preprint without replication → ``T2_PREPRINT``.
    6. ``crossref`` / ``openalex`` (DOI-bearing) → ``T1_PEER_REVIEWED``
       (assumed peer-reviewed; downstream overrides may demote).
    7. ``github`` / ``huggingface`` → ``T2_CODE_RELEASE``.
    8. Anything else → preserve ``LEGACY``.
    """
    tier = override
    if tier is None:
        tier = _classify(evidence, retractions, authority, replication)
    return Evidence(
        kind=evidence.kind,
        locator=evidence.locator,
        hash=evidence.hash,
        captured_ts=evidence.captured_ts,
        note=evidence.note,
        source_kind=evidence.source_kind,
        source_id=evidence.source_id,
        source_version=evidence.source_version,
        trust_tier=tier.value,
    )


def _classify(
    evidence: Evidence,
    retractions: RetractionWatchDB | None,
    authority: AuthoritySignals | None,    # noqa: ARG001 — reserved for venue demotions
    replication: ReplicationTracker | None,
) -> TrustTier:
    doi = _doi_from_evidence(evidence)
    if retractions is not None and doi and retractions.is_retracted(doi):
        return TrustTier.RED_RETRACTED
    sk = (evidence.source_kind or "").lower()
    if sk in ("web_search",):
        return TrustTier.T3_CLAIM_WITHOUT_EVIDENCE
    if sk in ("rss", "rss_feed"):
        return TrustTier.T3_DISCUSSION
    if sk in ("arxiv", "biorxiv", "medrxiv"):
        if replication is not None and doi and replication.has_replication(doi):
            return TrustTier.T1_PREPRINT_VERIFIED
        return TrustTier.T2_PREPRINT
    if sk in ("crossref", "openalex", "pubmed"):
        return TrustTier.T1_PEER_REVIEWED
    if sk in ("github", "huggingface"):
        return TrustTier.T2_CODE_RELEASE
    return TrustTier.LEGACY


def _doi_from_evidence(evidence: Evidence) -> str:
    if evidence.source_kind in ("crossref", "pubmed") and evidence.source_id:
        return evidence.source_id
    loc = evidence.locator or ""
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if loc.startswith(prefix):
            return loc[len(prefix):]
    return ""


__all__ = ["apply_trust_label"]
