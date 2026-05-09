"""Elo math + JSONL ledger (P32).

Standard Elo with K=24 (configurable). Every debate writes one row to
``tournament.jsonl`` so replay reconstructs the ranking
deterministically. The default starting rating is 1200.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from threading import Lock


_DEFAULT_K: int = 24
_DEFAULT_RATING: int = 1200


def k_factor_default() -> int:
    return _DEFAULT_K


def expected_score(rating_a: float, rating_b: float) -> float:
    """Standard Elo expectation that A beats B."""
    return 1.0 / (1.0 + 10.0 ** ((rating_b - rating_a) / 400.0))


def update_elo(
    rating_a: float,
    rating_b: float,
    *,
    score_a: float,
    k: int = _DEFAULT_K,
) -> tuple[float, float]:
    """Return updated ratings given A's score in [0, 1].

    ``score_a = 1.0`` means A won; ``0.0`` means A lost; ``0.5`` means
    draw. The K factor scales the magnitude of the update.
    """
    if not 0.0 <= score_a <= 1.0:
        raise ValueError(f"update_elo: score_a out of range: {score_a}")
    expected_a = expected_score(rating_a, rating_b)
    delta = k * (score_a - expected_a)
    return rating_a + delta, rating_b - delta


@dataclass(frozen=True)
class EloEntry:
    """One ledger row recording a debate outcome."""

    debate_id: str
    a_id: str
    b_id: str
    a_rating_before: float
    b_rating_before: float
    a_rating_after: float
    b_rating_after: float
    score_a: float                  # 1.0 / 0.5 / 0.0
    judge_family: str
    ts: float

    def to_json(self) -> dict:
        return {
            "debate_id": self.debate_id,
            "a_id": self.a_id,
            "b_id": self.b_id,
            "a_rating_before": self.a_rating_before,
            "b_rating_before": self.b_rating_before,
            "a_rating_after": self.a_rating_after,
            "b_rating_after": self.b_rating_after,
            "score_a": self.score_a,
            "judge_family": self.judge_family,
            "ts": self.ts,
        }

    @classmethod
    def from_json(cls, row: dict) -> "EloEntry":
        return cls(
            debate_id=str(row["debate_id"]),
            a_id=str(row["a_id"]),
            b_id=str(row["b_id"]),
            a_rating_before=float(row["a_rating_before"]),
            b_rating_before=float(row["b_rating_before"]),
            a_rating_after=float(row["a_rating_after"]),
            b_rating_after=float(row["b_rating_after"]),
            score_a=float(row["score_a"]),
            judge_family=str(row["judge_family"]),
            ts=float(row["ts"]),
        )


class EloLedger:
    """Append-only JSONL of ``EloEntry`` rows + in-memory rating cache.

    Replay-safe: rebuilds ratings on load by replaying every row.
    """

    DEFAULT_RATING: int = _DEFAULT_RATING

    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._ratings: dict[str, float] = {}
        self._lock = Lock()
        self._load()

    @property
    def path(self) -> Path:
        return self._path

    def rating(self, hypothesis_id: str) -> float:
        return self._ratings.get(hypothesis_id, float(self.DEFAULT_RATING))

    def all_ratings(self) -> dict[str, float]:
        return dict(self._ratings)

    def append(self, entry: EloEntry) -> None:
        with self._lock:
            with self._path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry.to_json(), sort_keys=True))
                fh.write("\n")
            self._ratings[entry.a_id] = entry.a_rating_after
            self._ratings[entry.b_id] = entry.b_rating_after

    def _load(self) -> None:
        if not self._path.exists():
            return
        with self._path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                entry = EloEntry.from_json(json.loads(line))
                self._ratings[entry.a_id] = entry.a_rating_after
                self._ratings[entry.b_id] = entry.b_rating_after


__all__ = [
    "EloEntry",
    "EloLedger",
    "expected_score",
    "k_factor_default",
    "update_elo",
]
