"""Cost-bounded poller — runs one cycle over a registry."""
from __future__ import annotations

from dataclasses import dataclass, field

from .novelty import NoveltyScorer
from .registry import WatchRegistry
from .targets import WatchHit, WatchTarget


@dataclass
class PollResult:
    polled_targets: int = 0
    raw_hits: int = 0
    survivors: int = 0
    hits: list[WatchHit] = field(default_factory=list)


class Poller:
    """Poll every enabled watch entry once, dedupe, score for novelty.

    The cost ceiling is implicit in the registered target adapters
    (each carries its own ``max_results`` cap) — the poller does not
    add an outer LLM cost since the novelty scorer is fast-slot only.
    """

    def __init__(
        self,
        registry: WatchRegistry,
        *,
        targets: dict[str, WatchTarget],
        scorer: NoveltyScorer | None = None,
    ) -> None:
        self._registry = registry
        self._targets = dict(targets)
        self._scorer = scorer or NoveltyScorer()

    def poll_once(self) -> PollResult:
        result = PollResult()
        for entry in self._registry.enabled():
            target = self._targets.get(entry.target_kind)
            if target is None:
                continue
            try:
                raw = target.fetch(entry.target_args)
            except Exception:  # noqa: BLE001
                continue
            result.polled_targets += 1
            result.raw_hits += len(raw)
            kw = entry.target_args.get("keywords") or []
            scorer = NoveltyScorer(keywords=tuple(kw)) if kw else self._scorer
            survivors = scorer.filter(raw, already_seen=entry.seen_ids or ())
            self._registry.mark_polled(entry, new_seen=[h.target_id for h in survivors])
            result.survivors += len(survivors)
            result.hits.extend(survivors)
        return result


__all__ = ["PollResult", "Poller"]
