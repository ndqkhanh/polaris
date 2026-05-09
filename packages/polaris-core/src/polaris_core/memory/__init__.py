"""Polaris memory layer — block 03 (graph), 04 (wiki), 05 (reasoning bank), 06 (provenance).

Public API:

    from polaris_core.memory import (
        ProgramGraph, NodeKind, EdgeKind, GraphNode, GraphEdge,
        ResearchWiki, WikiPage,
        ReasoningBank, ReasoningEntry,
        ProvenanceLedger, Claim, Evidence,
    )

All four stores are filesystem-first (JSONL or markdown) so the entire
research program is grep-able, version-controlled, and recoverable
without a running runtime. Schemas live alongside the stores so the
contract is colocated with the persistence.
"""
from __future__ import annotations

from .graph import EdgeKind, GraphEdge, GraphNode, NodeKind, ProgramGraph
from .memory_tools import (
    AlternativeResolver,
    GateFn,
    GateOutcome,
    ImproveResult,
    MemoryToolset,
    PassageResolver,
    three_gate_and,
)
from .ppr_fusion import (
    Embedder,
    EntityExtractor,
    HashEmbedder,
    PersonalizedPageRank,
    PPRRetriever,
    RetrievalResult,
    TitleEntityExtractor,
    cosine,
    graph_to_adjacency,
)
from .provenance import Claim, Evidence, ProvenanceLedger
from .reasoning_bank import ReasoningBank, ReasoningEntry
from .wiki import ResearchWiki, WikiPage

__all__ = [
    "AlternativeResolver",
    "Claim",
    "EdgeKind",
    "Embedder",
    "EntityExtractor",
    "Evidence",
    "GateFn",
    "GateOutcome",
    "GraphEdge",
    "GraphNode",
    "HashEmbedder",
    "ImproveResult",
    "MemoryToolset",
    "NodeKind",
    "PPRRetriever",
    "PassageResolver",
    "PersonalizedPageRank",
    "ProgramGraph",
    "ProvenanceLedger",
    "ReasoningBank",
    "ReasoningEntry",
    "ResearchWiki",
    "RetrievalResult",
    "TitleEntityExtractor",
    "WikiPage",
    "cosine",
    "graph_to_adjacency",
    "three_gate_and",
]
