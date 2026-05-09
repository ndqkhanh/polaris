"""P42 — PPR-fusion retrieval tests."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from polaris_core.memory import (
    Claim,
    Evidence,
    NodeKind,
    EdgeKind,
    ProgramGraph,
)
from polaris_core.memory.graph.edges import EdgeKind as _EK   # ensure imported
from polaris_core.memory.ppr_fusion import (
    HashEmbedder,
    PPRRetriever,
    PersonalizedPageRank,
    TitleEntityExtractor,
    cosine,
    graph_to_adjacency,
)


def _claim(claim_id: str, text: str, *, program_node_id: str | None = None,
           emitted_ts: float | None = None) -> Claim:
    return Claim(
        claim_id=claim_id, text=text,
        emitted_by="test", emitted_ts=emitted_ts or time.time(),
        program_node_id=program_node_id,
    )


def _seeded_graph(tmp_path: Path) -> ProgramGraph:
    g = ProgramGraph(tmp_path)
    g.add_node("transformers", NodeKind.PAPER, title="Transformers paper")
    g.add_node("attention", NodeKind.IDEA, title="Attention mechanism")
    g.add_node("softmax", NodeKind.IDEA, title="Softmax function")
    g.add_node("vacation", NodeKind.IDEA, title="Vacation policy")
    g.add_edge("transformers", "attention", EdgeKind.CITES)
    g.add_edge("attention", "softmax", EdgeKind.DERIVES_FROM)
    return g


# --- HashEmbedder + cosine ------------------------------------------------


def test_hash_embedder_normalises() -> None:
    e = HashEmbedder(dim=64)
    out = e.embed_batch(["the quick brown fox"])
    assert len(out[0]) == 64
    norm = sum(v * v for v in out[0]) ** 0.5
    assert norm == pytest.approx(1.0, abs=1e-6) or norm == 0.0


def test_hash_embedder_similar_text_higher_cosine() -> None:
    e = HashEmbedder(dim=128)
    [v_a, v_b, v_far] = e.embed_batch([
        "transformer attention dot product softmax",
        "transformer attention with softmax",
        "annual leave vacation policy",
    ])
    assert cosine(v_a, v_b) > cosine(v_a, v_far)


# --- TitleEntityExtractor -------------------------------------------------


def test_title_entity_extractor_matches_query_to_titles(tmp_path: Path) -> None:
    g = _seeded_graph(tmp_path)
    ee = TitleEntityExtractor()
    matches = ee.extract("how does the attention mechanism work?", graph=g)
    assert "attention" in matches


def test_title_entity_extractor_empty_query(tmp_path: Path) -> None:
    g = _seeded_graph(tmp_path)
    ee = TitleEntityExtractor()
    assert ee.extract("", graph=g) == ()


def test_title_entity_extractor_no_match(tmp_path: Path) -> None:
    g = _seeded_graph(tmp_path)
    ee = TitleEntityExtractor()
    assert ee.extract("photosynthesis chlorophyll", graph=g) == ()


# --- PPR walk ------------------------------------------------------------


def test_ppr_walk_seeds_dominate() -> None:
    """A seeded node should have higher PPR weight than its neighbours."""
    adj = {"a": ["b", "c"], "b": ["a"], "c": ["a"], "d": []}
    walk = PersonalizedPageRank(alpha=0.3).walk(adjacency=adj, seeds=["a"])
    assert walk["a"] > walk["b"]
    assert walk["a"] > walk["d"]


def test_ppr_walk_uniform_when_no_seeds() -> None:
    """No seeds → uniform restart distribution; every node gets non-zero weight."""
    adj = {"a": ["b"], "b": ["a"], "c": []}
    walk = PersonalizedPageRank(alpha=0.5).walk(adjacency=adj, seeds=[])
    assert all(w > 0 for w in walk.values())


def test_ppr_walk_unknown_seed_falls_back_to_uniform() -> None:
    adj = {"a": ["b"], "b": ["a"]}
    walk = PersonalizedPageRank().walk(adjacency=adj, seeds=["ghost"])
    assert walk["a"] > 0
    assert walk["b"] > 0


def test_graph_to_adjacency_includes_reverse_edges(tmp_path: Path) -> None:
    g = _seeded_graph(tmp_path)
    adj = graph_to_adjacency(g)
    # transformers → attention edge; reverse is added too
    assert "attention" in adj["transformers"]
    assert "transformers" in adj["attention"]


# --- PPRRetriever --------------------------------------------------------


def test_retriever_returns_relevant_claim_first(tmp_path: Path) -> None:
    g = _seeded_graph(tmp_path)
    retriever = PPRRetriever(graph=g)
    claims = [
        _claim("c1", "Attention computes weighted sum via softmax",
               program_node_id="attention"),
        _claim("c2", "Vacation policy: unlimited annual leave",
               program_node_id="vacation"),
        _claim("c3", "Transformers use multi-head attention",
               program_node_id="transformers"),
    ]
    retriever.build_index(claims)
    results = retriever.retrieve("how does attention work in transformers?", top_k=2)
    ids = [r.claim.claim_id for r in results]
    # c1 or c3 should be on top; c2 should NOT.
    assert "c2" not in ids
    assert ids[0] in ("c1", "c3")


def test_retriever_respects_top_k(tmp_path: Path) -> None:
    g = _seeded_graph(tmp_path)
    retriever = PPRRetriever(graph=g)
    claims = [
        _claim("c1", "Attention works via softmax", program_node_id="attention"),
        _claim("c2", "Softmax normalises a vector", program_node_id="softmax"),
        _claim("c3", "Transformers cite attention", program_node_id="transformers"),
    ]
    retriever.build_index(claims)
    results = retriever.retrieve("attention", top_k=1)
    assert len(results) == 1


def test_retriever_alpha_pure_dense(tmp_path: Path) -> None:
    """alpha=1.0 → pure embedding cosine; PPR weight ignored."""
    g = _seeded_graph(tmp_path)
    retriever = PPRRetriever(graph=g, alpha=1.0)
    claims = [
        _claim("c1", "Attention works via softmax"),  # no anchor
        _claim("c2", "Vacation policy is unlimited"),  # no anchor
    ]
    retriever.build_index(claims)
    results = retriever.retrieve("attention softmax", top_k=2)
    # With pure-dense, c1 wins on cosine.
    assert results[0].claim.claim_id == "c1"


def test_retriever_alpha_pure_ppr_uses_anchors(tmp_path: Path) -> None:
    """alpha=0.0 → pure PPR; embeddings ignored. Claims with anchored
    program_node_ids matching query entities should win."""
    g = _seeded_graph(tmp_path)
    retriever = PPRRetriever(graph=g, alpha=0.0)
    claims = [
        _claim("c1", "completely unrelated text", program_node_id="attention"),
        _claim("c2", "completely unrelated text", program_node_id="vacation"),
    ]
    retriever.build_index(claims)
    results = retriever.retrieve("attention mechanism", top_k=2)
    # PPR seed = "attention" → c1 anchored at "attention" wins.
    assert results[0].claim.claim_id == "c1"


def test_retriever_empty_index_returns_empty(tmp_path: Path) -> None:
    g = _seeded_graph(tmp_path)
    retriever = PPRRetriever(graph=g)
    retriever.build_index([])
    assert retriever.retrieve("anything") == []


def test_retriever_min_score_filter(tmp_path: Path) -> None:
    g = _seeded_graph(tmp_path)
    retriever = PPRRetriever(graph=g, alpha=1.0)
    claims = [_claim("c1", "completely orthogonal text")]
    retriever.build_index(claims)
    # With pure-dense + orthogonal text, score is low.
    results = retriever.retrieve("photosynthesis", top_k=5, min_score=0.5)
    assert results == []


def test_retriever_records_score_components(tmp_path: Path) -> None:
    g = _seeded_graph(tmp_path)
    retriever = PPRRetriever(graph=g)
    retriever.build_index([_claim("c1", "attention works", program_node_id="attention")])
    results = retriever.retrieve("attention", top_k=1)
    assert results
    r = results[0]
    assert r.cosine_score >= 0
    assert r.ppr_score >= 0
    assert "alpha=" in r.reason


def test_retriever_active_at_filter(tmp_path: Path) -> None:
    """active_at filters out claims invalid at the query timestamp.

    Backwards-compat path: claims without valid_at/invalid_at are
    treated as valid_at=emitted_ts, invalid_at=None.
    """
    g = _seeded_graph(tmp_path)
    retriever = PPRRetriever(graph=g)
    old_claim = _claim("old", "attention", emitted_ts=100.0)
    new_claim = _claim("new", "attention", emitted_ts=200.0)
    retriever.build_index([old_claim, new_claim])
    # query_ts=150 → old (valid_at=100) admitted, new (valid_at=200) excluded
    results = retriever.retrieve("attention", top_k=5, active_at=150.0)
    ids = {r.claim.claim_id for r in results}
    assert "old" in ids
    assert "new" not in ids
