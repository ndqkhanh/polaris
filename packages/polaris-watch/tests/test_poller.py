"""Poller end-to-end (registry + target + novelty scorer)."""
from __future__ import annotations

from dataclasses import dataclass

from polaris_watch import NoveltyScorer, Poller, WatchHit, WatchRegistry, enqueue_triage_tasks


@dataclass
class _StaticTarget:
    target_kind: str
    hits: list[WatchHit]

    def fetch(self, args):  # noqa: ARG002
        return list(self.hits)


def _hit(tid: str, title: str = "memory tier paper") -> WatchHit:
    return WatchHit(target_kind="arxiv_topic", target_id=tid, title=title, url=f"http://x/{tid}")


def test_poller_dedupes_via_seen_ids(tmp_path) -> None:
    reg = WatchRegistry(tmp_path)
    reg.add(
        target_kind="arxiv_topic",
        target_args={"category": "cs.LG", "keywords": ["memory"]},
        program_id="p",
    )
    target = _StaticTarget("arxiv_topic", [_hit("a"), _hit("b")])
    poller = Poller(reg, targets={"arxiv_topic": target})

    first = poller.poll_once()
    assert first.survivors == 2
    second = poller.poll_once()
    assert second.survivors == 0   # both ids seen on the prior cycle


def test_novelty_scorer_relevance_filter() -> None:
    scorer = NoveltyScorer(keywords=("memory", "tier"), min_relevance=0.5)
    hits = [
        _hit("a", title="Memory tier survey"),
        _hit("b", title="Cooking paper"),
    ]
    survivors = scorer.filter(hits, already_seen=[])
    assert {h.target_id for h in survivors} == {"a"}


def test_enqueue_triage_tasks_shape() -> None:
    hits = [_hit("a", title="Memory tier survey")]
    tasks = enqueue_triage_tasks(hits, program_id="thesis-2026")
    assert len(tasks) == 1
    t = tasks[0]
    assert t["program_id"] == "thesis-2026"
    assert t["skill"] == "idea-triage"
    assert t["args"]["target_id"] == "a"


def test_poller_skips_unknown_target_kind(tmp_path) -> None:
    reg = WatchRegistry(tmp_path)
    reg.add(target_kind="unknown_kind", target_args={}, program_id="p")
    poller = Poller(reg, targets={})
    result = poller.poll_once()
    assert result.polled_targets == 0
