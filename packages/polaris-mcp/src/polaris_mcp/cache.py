"""Hash-addressed disk cache for fetched bodies.

Every body retrieved by a source server is stored at
``<root>/sha256/<aa>/<bb>/<full-hash>`` with a sidecar
``<full-hash>.meta.json`` carrying ``(source_kind, source_id,
source_version, retrieved_at, content_type)``.

Subsequent fetches that produce a *different* hash for the same
``(source_kind, source_id, source_version)`` triple emit a tamper
event — the caller decides whether to escalate
(``Source.tampered`` HIR event in P21).
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any


@dataclass(frozen=True)
class CacheEntry:
    """One row in the hash-addressed cache."""

    sha256: str
    body_path: Path
    meta_path: Path
    source_kind: str
    source_id: str
    source_version: str
    retrieved_at: float
    content_type: str


class TamperEvidenceError(RuntimeError):
    """Raised when re-fetching the same (source_kind, source_id, source_version)
    yields a different content hash than the cached entry."""


class HashAddressedCache:
    """Content-hashed disk cache.

    Storage layout::

        <root>/index.jsonl                              # source_kind+id+version → sha256
        <root>/sha256/<aa>/<bb>/<full-hash>             # body bytes
        <root>/sha256/<aa>/<bb>/<full-hash>.meta.json   # sidecar metadata
    """

    def __init__(self, root: Path | str) -> None:
        self._root = Path(root)
        self._root.mkdir(parents=True, exist_ok=True)
        self._index_path = self._root / "index.jsonl"
        self._lock = Lock()
        self._index: dict[tuple[str, str, str], str] = {}
        self._hits = 0
        self._misses = 0
        self._load_index()

    @property
    def root(self) -> Path:
        return self._root

    @property
    def hits(self) -> int:
        return self._hits

    @property
    def misses(self) -> int:
        return self._misses

    def _key(self, source_kind: str, source_id: str, source_version: str) -> tuple[str, str, str]:
        return (source_kind, source_id, source_version)

    def _shard_path(self, sha: str) -> Path:
        return self._root / "sha256" / sha[:2] / sha[2:4] / sha

    def get(
        self,
        *,
        source_kind: str,
        source_id: str,
        source_version: str,
    ) -> CacheEntry | None:
        with self._lock:
            sha = self._index.get(self._key(source_kind, source_id, source_version))
            if sha is None:
                self._misses += 1
                return None
            body = self._shard_path(sha)
            meta = body.with_suffix(body.suffix + ".meta.json") if body.suffix else body.parent / f"{sha}.meta.json"
            if not body.exists() or not meta.exists():
                # Index points at a path that has been deleted; treat as miss.
                self._misses += 1
                return None
            self._hits += 1
            meta_doc = json.loads(meta.read_text(encoding="utf-8"))
            return CacheEntry(
                sha256=sha,
                body_path=body,
                meta_path=meta,
                source_kind=str(meta_doc.get("source_kind", source_kind)),
                source_id=str(meta_doc.get("source_id", source_id)),
                source_version=str(meta_doc.get("source_version", source_version)),
                retrieved_at=float(meta_doc.get("retrieved_at", 0.0)),
                content_type=str(meta_doc.get("content_type", "")),
            )

    def put(
        self,
        *,
        body: bytes,
        source_kind: str,
        source_id: str,
        source_version: str,
        content_type: str = "application/octet-stream",
        retrieved_at: float | None = None,
    ) -> CacheEntry:
        sha = hashlib.sha256(body).hexdigest()
        body_path = self._shard_path(sha)
        meta_path = body_path.parent / f"{sha}.meta.json"

        with self._lock:
            key = self._key(source_kind, source_id, source_version)
            existing = self._index.get(key)
            if existing is not None and existing != sha:
                raise TamperEvidenceError(
                    f"cache: tamper-evidence — {source_kind}:{source_id}@{source_version} "
                    f"changed hash from {existing} to {sha}"
                )

            body_path.parent.mkdir(parents=True, exist_ok=True)
            if not body_path.exists():
                body_path.write_bytes(body)

            meta_doc = {
                "source_kind": source_kind,
                "source_id": source_id,
                "source_version": source_version,
                "retrieved_at": retrieved_at if retrieved_at is not None else time.time(),
                "content_type": content_type,
                "size_bytes": len(body),
            }
            meta_path.write_text(json.dumps(meta_doc, sort_keys=True), encoding="utf-8")

            if existing != sha:
                self._index[key] = sha
                with self._index_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({**meta_doc, "sha256": sha}, sort_keys=True))
                    fh.write("\n")

            return CacheEntry(
                sha256=sha,
                body_path=body_path,
                meta_path=meta_path,
                source_kind=source_kind,
                source_id=source_id,
                source_version=source_version,
                retrieved_at=meta_doc["retrieved_at"],
                content_type=content_type,
            )

    def stats(self) -> dict[str, Any]:
        total = self._hits + self._misses
        return {
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": (self._hits / total) if total else 0.0,
            "entries": len(self._index),
        }

    def _load_index(self) -> None:
        if not self._index_path.exists():
            return
        with self._index_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                key = (
                    str(row.get("source_kind", "")),
                    str(row.get("source_id", "")),
                    str(row.get("source_version", "")),
                )
                sha = str(row.get("sha256", ""))
                if key[0] and sha:
                    self._index[key] = sha


__all__ = ["CacheEntry", "HashAddressedCache", "TamperEvidenceError"]
