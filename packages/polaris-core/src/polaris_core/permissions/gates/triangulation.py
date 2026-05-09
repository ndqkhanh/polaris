"""TriangulationGate — Contradiction-to-Consensus inter-source agreement.

[Contradiction-to-Consensus (arXiv 2602.18693)](https://arxiv.org/abs/2602.18693)
retrieves evidence for both a claim and its negation across federated
sources and quantifies inter-source disagreement as a confidence
signal. Polaris's federation already supplies typed source labels
(``source_kind``); this gate operationalises the disagreement check.

Algorithm (default, dependency-free):

1. Group evidence rows by ``source_kind``.
2. **No federation** — when only one ``source_kind`` covers the claim,
   triangulation is impossible; the gate emits a **warning** but
   passes (matching the existing T3-only soft-fail pattern).
3. **Disagreement signal** — when two or more source kinds disagree
   (defined by an Evidence ``note`` prefix of ``"AGREE:"`` /
   ``"DISAGREE:"`` or by a ``kind`` value of ``"counter-evidence"``),
   the gate trips with ``BL-CITE-TRIANGULATION``.
4. **Tier-weighted vote** — when source kinds agree, returns an
   agreement score weighted by trust tier (T1 weight=3, T2 weight=2,
   T3 weight=1, RED weight=0).

The gate does not currently fetch the negated claim's evidence — that
would belong to the retrieval layer. Callers that want the full C2C
loop should pre-populate the evidence list with both directions before
calling ``.evaluate``.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Sequence

from ...memory.provenance import Evidence


_BRIGHT_LINE_CODE: str = "BL-CITE-TRIANGULATION"

# Trust-tier weights for the agreement vote. Mirrors polaris-trust
# tier semantics without importing the package (no cross-package
# circular dependency).
_TIER_WEIGHTS: dict[str, int] = {
    "T1-PEER-REVIEWED": 3,
    "T1-PREPRINT-VERIFIED": 3,
    "T2-PREPRINT": 2,
    "T2-CODE-RELEASE": 2,
    "T3-DISCUSSION": 1,
    "T3-CLAIM-WITHOUT-EVIDENCE": 1,
    "RED-RETRACTED": 0,
    "RED-PREDATORY": 0,
    "legacy": 1,
}


@dataclass(frozen=True)
class TriangulationVerdict:
    """Outcome of one ``TriangulationGate.evaluate`` call."""

    ok: bool
    source_kinds: tuple[str, ...]
    agree_weight: int
    disagree_weight: int
    agreement_ratio: float          # agree / (agree + disagree); 1.0 when only agree
    reason: str
    bright_line: str | None = None
    speculative: bool = False       # set when only one source kind covers the claim


@dataclass
class TriangulationGate:
    """Inter-source agreement check across federated evidence.

    Default behaviour is intentionally strict: *any* non-RED-tier
    disagreement signal across two or more source kinds trips the
    gate. RED-tier evidence carries weight zero so it cannot
    single-handedly trigger a trip — that matches the existing
    TrustGateHook semantics in polaris-trust.
    """

    min_source_kinds: int = 2          # below this → speculative pass
    min_agreement_ratio: float = 0.5

    def evaluate(
        self,
        claim_text: str,
        evidence: Sequence[Evidence],
    ) -> TriangulationVerdict:
        if not evidence:
            return TriangulationVerdict(
                ok=False,
                source_kinds=(),
                agree_weight=0,
                disagree_weight=0,
                agreement_ratio=0.0,
                reason=f"{_BRIGHT_LINE_CODE}: no evidence rows",
                bright_line=_BRIGHT_LINE_CODE,
            )
        groups: dict[str, list[Evidence]] = defaultdict(list)
        for e in evidence:
            kind_key = e.source_kind or "unknown"
            groups[kind_key].append(e)
        source_kinds = tuple(sorted(groups.keys()))

        agree_weight = 0
        disagree_weight = 0
        for kind_key, rows in groups.items():
            kind_weight = max(_tier_weight(r) for r in rows)
            disagrees = any(_is_disagreement(r) for r in rows)
            if disagrees:
                disagree_weight += kind_weight
            else:
                agree_weight += kind_weight

        total = agree_weight + disagree_weight
        ratio = (agree_weight / total) if total > 0 else 0.0

        if len(groups) < self.min_source_kinds:
            return TriangulationVerdict(
                ok=True,
                source_kinds=source_kinds,
                agree_weight=agree_weight,
                disagree_weight=disagree_weight,
                agreement_ratio=ratio,
                reason=(
                    f"{_BRIGHT_LINE_CODE}: only {len(groups)} source kind(s); "
                    "surfacing as speculative (untriangulated)"
                ),
                bright_line=_BRIGHT_LINE_CODE,
                speculative=True,
            )

        # Strict trip: any non-zero disagreement weight across federated
        # source kinds counts. The agreement_ratio gate is a softer
        # cap kept for callers that want to override with a lenient
        # threshold (set ``min_agreement_ratio=0.0`` to disable).
        if disagree_weight > 0 or ratio < self.min_agreement_ratio:
            return TriangulationVerdict(
                ok=False,
                source_kinds=source_kinds,
                agree_weight=agree_weight,
                disagree_weight=disagree_weight,
                agreement_ratio=ratio,
                reason=(
                    f"{_BRIGHT_LINE_CODE}: inter-source disagreement "
                    f"weight={disagree_weight}, agreement ratio={ratio:.2f}"
                ),
                bright_line=_BRIGHT_LINE_CODE,
            )
        return TriangulationVerdict(
            ok=True,
            source_kinds=source_kinds,
            agree_weight=agree_weight,
            disagree_weight=disagree_weight,
            agreement_ratio=ratio,
            reason=f"triangulation-gate: ok (ratio={ratio:.2f})",
        )


def _tier_weight(evidence: Evidence) -> int:
    return _TIER_WEIGHTS.get(evidence.trust_tier, 1)


def _is_disagreement(evidence: Evidence) -> bool:
    note = (evidence.note or "").upper()
    if note.startswith("DISAGREE:"):
        return True
    if evidence.kind == "counter-evidence":
        return True
    return False


__all__ = ["TriangulationGate", "TriangulationVerdict"]
