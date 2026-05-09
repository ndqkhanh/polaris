"""Phase 1f: ``research-lit`` end-to-end workflow test.

Drives the agent loop through the full search → fetch → summarise →
synthesise → emit-claim sequence using a scripted MockExecutor and a
cross-family MockReviewer. Asserts on:

- Program graph has Program, Question, Paper, and Claim nodes with edges.
- Wiki has per-paper summary pages plus a synthesis page.
- Provenance ledger has the emitted claim with paper-evidence rows.
- Reviewer was invoked (LoopOutcome.review_verdict is set).
- HIR events file exists and is non-empty.
"""
from __future__ import annotations

import json
from pathlib import Path

from polaris_core.models import (
    CrossModelPair,
    MockExecutor,
    MockReviewer,
    ScriptedResponse,
    ToolCallRequest,
)
from polaris_skills.builtin.research_lit.tools import CorpusPaper, LiteratureCorpus
from polaris_skills.workflows.lit_survey import run


def _corpus() -> LiteratureCorpus:
    c = LiteratureCorpus()
    c.add(
        CorpusPaper(
            paper_id="rag-001",
            title="A Survey of Retrieval-Augmented Generation",
            body="RAG systems combine retrievers with generators...",
            venue="ACL",
            year=2023,
        ),
        terms=["rag", "retrieval"],
    )
    c.add(
        CorpusPaper(
            paper_id="rag-002",
            title="Failure Modes of Retrieval Augmentation",
            body="Common failures: stale index, retriever drift, prompt poisoning...",
            venue="EMNLP",
            year=2024,
        ),
        terms=["rag", "failure"],
    )
    return c


def _executor_script() -> list[ScriptedResponse]:
    """Walk the canonical lit-survey sequence."""
    return [
        # 1) search
        ScriptedResponse(
            text="searching",
            tool_calls=(
                ToolCallRequest(
                    id="t-1",
                    name="lit_search",
                    arguments={"query": "rag failure modes", "limit": 2},
                ),
            ),
        ),
        # 2) fetch first
        ScriptedResponse(
            text="fetching first",
            tool_calls=(
                ToolCallRequest(
                    id="t-2",
                    name="lit_fetch",
                    arguments={"paper_id": "rag-001"},
                ),
            ),
        ),
        # 3) summarise first
        ScriptedResponse(
            text="summarising first",
            tool_calls=(
                ToolCallRequest(
                    id="t-3",
                    name="lit_summarise",
                    arguments={
                        "paper_id": "rag-001",
                        "summary": "Survey of RAG: retrieve then generate.",
                    },
                ),
            ),
        ),
        # 4) fetch second
        ScriptedResponse(
            text="fetching second",
            tool_calls=(
                ToolCallRequest(
                    id="t-4",
                    name="lit_fetch",
                    arguments={"paper_id": "rag-002"},
                ),
            ),
        ),
        # 5) summarise second
        ScriptedResponse(
            text="summarising second",
            tool_calls=(
                ToolCallRequest(
                    id="t-5",
                    name="lit_summarise",
                    arguments={
                        "paper_id": "rag-002",
                        "summary": "Failure modes of RAG: stale index, drift, poisoning.",
                    },
                ),
            ),
        ),
        # 6) synthesise
        ScriptedResponse(
            text="synthesising",
            tool_calls=(
                ToolCallRequest(
                    id="t-6",
                    name="lit_synthesize",
                    arguments={
                        "paper_ids": ["rag-001", "rag-002"],
                        "synthesis": (
                            "RAG fails primarily through stale indices and "
                            "retriever drift; mitigations include online "
                            "evaluation and freshness scoring."
                        ),
                    },
                ),
            ),
        ),
        # 7) emit claim with provenance
        ScriptedResponse(
            text="emitting claim",
            tool_calls=(
                ToolCallRequest(
                    id="t-7",
                    name="lit_emit_claim",
                    arguments={
                        "claim_id": "rag-failure-claim-1",
                        "text": (
                            "Stale indices and retriever drift are the two "
                            "dominant RAG failure modes documented in the "
                            "2023-2024 literature."
                        ),
                        "evidence_paper_ids": ["rag-001", "rag-002"],
                        "emitted_by": "executor-mock",
                    },
                ),
            ),
        ),
        # 8) finish
        ScriptedResponse(text="lit-survey complete"),
    ]


def _reviewer_script() -> list[ScriptedResponse]:
    return [ScriptedResponse(text="verdict: supported")]


def test_lit_survey_workflow_end_to_end(tmp_path: Path) -> None:
    pair = CrossModelPair(
        executor=MockExecutor(script=_executor_script()),
        reviewer=MockReviewer(script=_reviewer_script()),
    )
    result = run(
        question="What are the main failure modes of RAG?",
        program_dir=tmp_path,
        models=pair,
        corpus=_corpus(),
    )

    # Loop drove eight executor turns plus one reviewer call
    assert result.outcome.iterations == 8
    assert result.outcome.tool_calls_made == 7
    assert result.outcome.review_verdict == "verdict: supported"
    assert result.outcome.final_text == "lit-survey complete"

    # Graph: program + question + 2 papers + 1 claim
    nodes = result.workspace.graph.all_nodes()
    by_kind: dict[str, list] = {}
    for n in nodes:
        by_kind.setdefault(n.kind.value, []).append(n)
    assert len(by_kind["program"]) == 1
    assert len(by_kind["question"]) == 1
    assert len(by_kind["paper"]) == 2
    assert len(by_kind["claim"]) == 1

    # Edges: program-motivates-question, question-cites-paper x2, paper-supports-claim x2
    edges = result.workspace.graph.all_edges()
    edge_kinds = sorted(e.kind.value for e in edges)
    assert edge_kinds.count("motivates") == 1
    assert edge_kinds.count("cites") == 2
    assert edge_kinds.count("supports") == 2

    # Wiki: 2 per-paper summaries + 1 synthesis page
    slugs = result.wiki_slugs
    assert any(s.startswith("summary") for s in slugs)
    assert any(s.startswith("synthesis") for s in slugs)
    assert len(slugs) == 3

    # Provenance: one claim with 2 paper-evidence rows
    claims = result.workspace.ledger.all()
    assert len(claims) == 1
    assert result.claim_ids == ["rag-failure-claim-1"]
    claim = claims[0]
    assert len(claim.evidence) == 2
    assert {e.kind for e in claim.evidence} == {"paper"}

    # HIR events file exists with at least one model.call + one tool.result
    events_path = tmp_path / ".polaris" / "events" / "events.jsonl"
    assert events_path.exists()
    kinds = [
        json.loads(line)["kind"]
        for line in events_path.read_text(encoding="utf-8").splitlines()
    ]
    assert kinds.count("Model.call") >= 8     # 8 executor + 1 reviewer
    assert kinds.count("Tool.result") == 7
    assert "AgentLoop.start" in kinds
    assert "AgentLoop.end" in kinds


def test_lit_survey_workflow_blocks_emit_claim_without_evidence(tmp_path: Path) -> None:
    """If the script tries to emit a claim with no evidence, the tool errors."""
    bad_emit = [
        ScriptedResponse(
            text="emit-bad",
            tool_calls=(
                ToolCallRequest(
                    id="t-1",
                    name="lit_emit_claim",
                    arguments={
                        "claim_id": "no-ev",
                        "text": "An unsupported claim.",
                        "evidence_paper_ids": [],
                    },
                ),
            ),
        ),
        ScriptedResponse(text="done"),
    ]
    pair = CrossModelPair(executor=MockExecutor(script=bad_emit))
    result = run(
        question="How does this break?",
        program_dir=tmp_path,
        models=pair,
        corpus=_corpus(),
    )
    # The emit_claim tool errors out because evidence_paper_ids was empty;
    # no claim ends up in the ledger.
    assert result.claim_ids == []
    # The transcript should carry the error.
    tool_msgs = [m for m in result.outcome.transcript if m.get("role") == "tool"]
    assert tool_msgs[0]["is_error"] is True
    assert "non-empty list" in tool_msgs[0]["content"]
