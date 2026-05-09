"""Append-only provenance ledger.

Schema (one JSONL row per claim):

    claim_id, text, emitted_by, emitted_ts,
    evidence: [
        { kind, locator, hash, captured_ts },
        ...
    ],
    verdict: { reviewer_model_id, verdict, rationale, ts } | null,
    program_node_id: str | null

Evidence kinds we expect (extensible):

- ``url``       — web URL (block 18 web fetch + page hash)
- ``paper``     — Paper graph node id
- ``run``       — experiment run id (block 12 lab notebook)
- ``artifact``  — Artifact graph node id
- ``snippet``   — verbatim quote with char range

The ledger is intentionally narrow: it records *what was claimed and on
what basis*. Audit reasoning (was the verifier convinced?) lives in the
``verdict`` block; rejecting a claim before emission is ClaimGate's job
(block 08).
"""
from __future__ import annotations

import json
import time
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any


@dataclass(frozen=True)
class Evidence:
    """One piece of evidence backing a claim.

    v2.1 (P21) extended this row with federated-source labels:
    ``source_kind``, ``source_id``, ``source_version`` and ``trust_tier``.
    All four are optional with backwards-compatible defaults — rows
    written before P21 read back with ``trust_tier="legacy"`` so an
    audit can tell pre-federation evidence from post-federation
    evidence at a glance.
    """

    kind: str
    locator: str         # URL, node id, run id, etc.
    hash: str = ""       # content hash for tamper-evidence (== content_sha256)
    captured_ts: float = 0.0  # == retrieved_at
    note: str = ""

    # v2.1 federated-source fields (P21). Defaults preserve legacy rows.
    source_kind: str = ""        # e.g. "arxiv", "openalex", "crossref", "github"
    source_id: str = ""          # canonical id within the source
    source_version: str = ""     # e.g. arXiv version "v2", crossref "deposited" date
    trust_tier: str = "legacy"   # set by polaris-trust (P24); legacy until labelled

    def to_json(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "locator": self.locator,
            "hash": self.hash,
            "captured_ts": self.captured_ts,
            "note": self.note,
            "source_kind": self.source_kind,
            "source_id": self.source_id,
            "source_version": self.source_version,
            "trust_tier": self.trust_tier,
        }

    @classmethod
    def from_json(cls, row: dict[str, Any]) -> Evidence:
        return cls(
            kind=str(row["kind"]),
            locator=str(row["locator"]),
            hash=str(row.get("hash", "")),
            captured_ts=float(row.get("captured_ts", 0.0)),
            note=str(row.get("note", "")),
            source_kind=str(row.get("source_kind", "")),
            source_id=str(row.get("source_id", "")),
            source_version=str(row.get("source_version", "")),
            trust_tier=str(row.get("trust_tier", "legacy")),
        )


@dataclass(frozen=True)
class Claim:
    """One emitted claim with its evidence chain and verdict.

    v2.5 (P43) added temporal-validity fields:

    * ``valid_at`` — when the claim begins to be true; defaults to
      ``emitted_ts`` for legacy rows.
    * ``invalid_at`` — when the claim was retracted / superseded; ``None``
      means still valid. Set via ``ProvenanceLedger.retract()``.
    * ``retraction_reason`` — human-readable rationale; required when
      ``invalid_at`` is set (enforced by ``BL-CLAIM-RETRACT-AUDIT``).

    The pattern matches Graphiti / Zep's bi-temporal facts model.
    """

    claim_id: str
    text: str
    emitted_by: str          # model_id of the executor that produced it
    emitted_ts: float
    evidence: tuple[Evidence, ...] = ()
    verdict: dict[str, Any] | None = None
    program_node_id: str | None = None

    # v2.5 P43 — temporal validity
    valid_at: float | None = None      # default = emitted_ts
    invalid_at: float | None = None    # None = still valid
    retraction_reason: str = ""        # populated when invalid_at is set

    def to_json(self) -> dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "text": self.text,
            "emitted_by": self.emitted_by,
            "emitted_ts": self.emitted_ts,
            "evidence": [e.to_json() for e in self.evidence],
            "verdict": dict(self.verdict) if self.verdict else None,
            "program_node_id": self.program_node_id,
            "valid_at": self.valid_at,
            "invalid_at": self.invalid_at,
            "retraction_reason": self.retraction_reason,
        }

    @classmethod
    def from_json(cls, row: dict[str, Any]) -> Claim:
        valid_at_raw = row.get("valid_at")
        invalid_at_raw = row.get("invalid_at")
        return cls(
            claim_id=str(row["claim_id"]),
            text=str(row["text"]),
            emitted_by=str(row["emitted_by"]),
            emitted_ts=float(row["emitted_ts"]),
            evidence=tuple(Evidence.from_json(e) for e in row.get("evidence", [])),
            verdict=row.get("verdict"),
            program_node_id=row.get("program_node_id"),
            valid_at=float(valid_at_raw) if valid_at_raw is not None else None,
            invalid_at=float(invalid_at_raw) if invalid_at_raw is not None else None,
            retraction_reason=str(row.get("retraction_reason", "")),
        )

    def is_active_at(self, query_ts: float) -> bool:
        """True iff this claim is valid at ``query_ts``.

        Backwards-compat: rows without ``valid_at`` treat ``valid_at = emitted_ts``;
        rows without ``invalid_at`` are treated as still-valid.
        """
        valid_at = self.valid_at if self.valid_at is not None else self.emitted_ts
        if query_ts < valid_at:
            return False
        if self.invalid_at is not None and query_ts >= self.invalid_at:
            return False
        return True

    @property
    def is_retracted(self) -> bool:
        """True iff this claim has an ``invalid_at`` set (regardless of query_ts)."""
        return self.invalid_at is not None


class ProvenanceLedger:
    """Append-only JSONL ledger of claims."""

    def __init__(self, program_dir: Path | str) -> None:
        self._dir = Path(program_dir) / "provenance"
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path = self._dir / "claims.jsonl"
        self._lock = Lock()
        self._claims: dict[str, Claim] = {}
        self._load()

    @property
    def path(self) -> Path:
        return self._path

    def append(
        self,
        *,
        claim_id: str,
        text: str,
        emitted_by: str,
        evidence: Iterable[Evidence] = (),
        verdict: dict[str, Any] | None = None,
        program_node_id: str | None = None,
        valid_at: float | None = None,
    ) -> Claim:
        if not text.strip():
            raise ValueError("provenance: claim text is empty")
        emitted_ts = time.time()
        claim = Claim(
            claim_id=claim_id,
            text=text,
            emitted_by=emitted_by,
            emitted_ts=emitted_ts,
            evidence=tuple(evidence),
            verdict=dict(verdict) if verdict else None,
            program_node_id=program_node_id,
            valid_at=valid_at if valid_at is not None else emitted_ts,
        )
        with self._lock:
            self._claims[claim_id] = claim
            with self._path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(claim.to_json(), sort_keys=True))
                f.write("\n")
        return claim

    def retract(
        self,
        claim_id: str,
        *,
        reason: str,
        retraction_ts: float | None = None,
    ) -> Claim:
        """Mark a claim as retracted.

        Appends a new ledger row with ``invalid_at`` populated; the
        original row remains for audit. ``BL-CLAIM-RETRACT-AUDIT``: a
        non-empty ``reason`` is required.
        """
        if not reason.strip():
            raise ValueError("provenance: retraction reason is required (BL-CLAIM-RETRACT-AUDIT)")
        with self._lock:
            if claim_id not in self._claims:
                raise KeyError(f"provenance: unknown claim {claim_id!r}")
            prev = self._claims[claim_id]
            ts = retraction_ts if retraction_ts is not None else time.time()
            retracted = Claim(
                claim_id=prev.claim_id,
                text=prev.text,
                emitted_by=prev.emitted_by,
                emitted_ts=prev.emitted_ts,
                evidence=prev.evidence,
                verdict=prev.verdict,
                program_node_id=prev.program_node_id,
                valid_at=prev.valid_at if prev.valid_at is not None else prev.emitted_ts,
                invalid_at=ts,
                retraction_reason=reason.strip(),
            )
            self._claims[claim_id] = retracted
            with self._path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(retracted.to_json(), sort_keys=True))
                f.write("\n")
        return retracted

    def un_retract(self, claim_id: str, *, reason: str) -> Claim:
        """Re-validate a previously retracted claim.

        Rare; user-driven. Appends a row with ``invalid_at = None`` and a
        re-validation ``retraction_reason`` (kept for audit).
        """
        if not reason.strip():
            raise ValueError("provenance: re-validation reason is required (BL-CLAIM-RETRACT-AUDIT)")
        with self._lock:
            if claim_id not in self._claims:
                raise KeyError(f"provenance: unknown claim {claim_id!r}")
            prev = self._claims[claim_id]
            if prev.invalid_at is None:
                return prev
            revalidated = Claim(
                claim_id=prev.claim_id,
                text=prev.text,
                emitted_by=prev.emitted_by,
                emitted_ts=prev.emitted_ts,
                evidence=prev.evidence,
                verdict=prev.verdict,
                program_node_id=prev.program_node_id,
                valid_at=prev.valid_at,
                invalid_at=None,
                retraction_reason=f"un-retracted: {reason.strip()}",
            )
            self._claims[claim_id] = revalidated
            with self._path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(revalidated.to_json(), sort_keys=True))
                f.write("\n")
        return revalidated

    def active_at(self, query_ts: float | None = None) -> tuple[Claim, ...]:
        """Return all claims valid at ``query_ts``. Defaults to now."""
        ts = query_ts if query_ts is not None else time.time()
        return tuple(c for c in self._claims.values() if c.is_active_at(ts))

    def active_now(self) -> tuple[Claim, ...]:
        """Convenience for ``active_at(time.time())``."""
        return self.active_at(None)

    def get(self, claim_id: str) -> Claim:
        return self._claims[claim_id]

    def has(self, claim_id: str) -> bool:
        return claim_id in self._claims

    def all(self) -> tuple[Claim, ...]:
        return tuple(self._claims.values())

    def __len__(self) -> int:
        return len(self._claims)

    def claims_for_node(self, node_id: str) -> tuple[Claim, ...]:
        return tuple(c for c in self._claims.values() if c.program_node_id == node_id)

    def _load(self) -> None:
        if not self._path.exists():
            return
        with self._path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                claim = Claim.from_json(json.loads(line))
                self._claims[claim.claim_id] = claim


__all__ = ["Claim", "Evidence", "ProvenanceLedger"]
