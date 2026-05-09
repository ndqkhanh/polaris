"""Phase 3: draft-preprint workflow E2E test."""
from __future__ import annotations

from pathlib import Path

from polaris_core.memory import Evidence, NodeKind, ProvenanceLedger
from polaris_core.models import (
    CrossModelPair,
    MockExecutor,
    MockReviewer,
    ScriptedResponse,
    ToolCallRequest,
)
from polaris_core.permissions import PermissionMode
from polaris_skills.workflows.draft import run


def _seed_program(tmp_path: Path) -> None:
    """Seed two emitted claims so the draft has provenance to cite."""
    led = ProvenanceLedger(tmp_path)
    led.append(
        claim_id="c-arch",
        text="The transformer attention layer dominates FLOPs at long sequence length.",
        emitted_by="seed",
        evidence=[Evidence(kind="paper", locator="paper:vaswani2017")],
        verdict={"reviewer_model_id": "rev", "verdict": "supported"},
    )
    led.append(
        claim_id="c-scale",
        text="Scaling laws hold across two orders of magnitude with constant slope.",
        emitted_by="seed",
        evidence=[Evidence(kind="paper", locator="paper:kaplan2020")],
        verdict={"reviewer_model_id": "rev", "verdict": "supported"},
    )


def _executor_script() -> list[ScriptedResponse]:
    return [
        ScriptedResponse(
            text="frontmatter",
            tool_calls=(
                ToolCallRequest(
                    id="t1",
                    name="set_frontmatter",
                    arguments={
                        "title": "On Attention Scaling",
                        "abstract": "We characterise attention compute and scaling laws.",
                        "authors": ["Polaris Author"],
                        "venue": "arXiv",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="cite vaswani",
            tool_calls=(
                ToolCallRequest(
                    id="t2",
                    name="cite_paper",
                    arguments={
                        "key": "vaswani2017",
                        "text": "Attention Is All You Need.",
                        "locator": "arXiv:1706.03762",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="cite kaplan",
            tool_calls=(
                ToolCallRequest(
                    id="t3",
                    name="cite_paper",
                    arguments={
                        "key": "kaplan2020",
                        "text": "Scaling Laws for Neural Language Models.",
                        "locator": "arXiv:2001.08361",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="intro section",
            tool_calls=(
                ToolCallRequest(
                    id="t4",
                    name="add_section",
                    arguments={
                        "heading": "Introduction",
                        "body": (
                            "Transformer attention layers dominate FLOPs at long "
                            "sequences; we revisit the scaling laws."
                        ),
                        "citation_keys": ["vaswani2017", "kaplan2020"],
                        "claim_ids": ["c-arch"],
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="method section",
            tool_calls=(
                ToolCallRequest(
                    id="t5",
                    name="add_section",
                    arguments={
                        "heading": "Method",
                        "body": (
                            "We replicate the attention compute analysis and "
                            "fit scaling laws over two orders of magnitude."
                        ),
                        "citation_keys": ["kaplan2020"],
                        "claim_ids": ["c-scale"],
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="run anonymity check",
            tool_calls=(
                ToolCallRequest(
                    id="t6",
                    name="review_anonymity_check",
                    arguments={"forbidden_authors": ["Polaris Author"]},
                ),
            ),
        ),
        # Anonymity check raises -- simulator captures error; LLM tries again
        ScriptedResponse(
            text="render anyway (test continues past tool error)",
            tool_calls=(
                ToolCallRequest(
                    id="t7",
                    name="review_claim_coverage_check",
                    arguments={},
                ),
            ),
        ),
        ScriptedResponse(
            text="related work check",
            tool_calls=(
                ToolCallRequest(
                    id="t8",
                    name="review_related_work_check",
                    arguments={},
                ),
            ),
        ),
        ScriptedResponse(
            text="render draft",
            tool_calls=(
                ToolCallRequest(
                    id="t9",
                    name="render_draft",
                    arguments={"slug": "attention-scaling"},
                ),
            ),
        ),
        ScriptedResponse(
            text="submit",
            tool_calls=(
                ToolCallRequest(
                    id="t10",
                    name="submit_preprint",
                    arguments={"slug": "attention-scaling", "target": "arxiv"},
                ),
            ),
        ),
        ScriptedResponse(text="done"),
    ]


def _reviewer_script() -> list[ScriptedResponse]:
    return [ScriptedResponse(text="verdict: supported")]


def test_draft_preprint_workflow_end_to_end(tmp_path: Path) -> None:
    _seed_program(tmp_path)
    pair = CrossModelPair(
        executor=MockExecutor(script=_executor_script()),
        reviewer=MockReviewer(script=_reviewer_script()),
    )
    # Use YOLO mode so the bright-lined submit step doesn't ASK during the
    # deterministic test. In practice this would always be NORMAL.
    result = run(
        program_dir=tmp_path,
        models=pair,
        permission_mode=PermissionMode.YOLO,
    )

    # Anonymity-check raised (forbidden author present), but the loop
    # continued and rendered anyway. We assert: render happened, submit
    # happened, claims/citations were registered.
    assert "attention-scaling" in result.wiki_slugs
    paper_keys = {c.key for c in result.workspace.citations.values()}
    assert paper_keys == {"vaswani2017", "kaplan2020"}

    # Each citation got a Paper graph node
    paper_nodes = [
        n.id for n in result.workspace.graph.nodes_of_kind(NodeKind.PAPER)
    ]
    assert "paper:vaswani2017" in paper_nodes
    assert "paper:kaplan2020" in paper_nodes

    # Cross-model audit happened
    assert result.outcome.review_verdict == "verdict: supported"

    # Tool dispatch reached submit_preprint despite the anonymity tool
    # raising mid-workflow.
    assert result.outcome.tool_calls_made >= 9


def test_draft_workflow_blocks_submit_in_normal_mode(tmp_path: Path) -> None:
    """In NORMAL mode, the bright-line submit step must be denied."""
    _seed_program(tmp_path)
    short_script = [
        ScriptedResponse(
            text="frontmatter",
            tool_calls=(
                ToolCallRequest(
                    id="t1",
                    name="set_frontmatter",
                    arguments={
                        "title": "X",
                        "abstract": "A",
                        "authors": ["Anon"],
                        "venue": "v",
                    },
                ),
            ),
        ),
        ScriptedResponse(
            text="submit",
            tool_calls=(
                ToolCallRequest(
                    id="t2",
                    name="submit_preprint",
                    arguments={"slug": "draft-x", "target": "arxiv"},
                ),
            ),
        ),
        ScriptedResponse(text="done"),
    ]
    pair = CrossModelPair(
        executor=MockExecutor(script=short_script),
        reviewer=MockReviewer(script=[ScriptedResponse(text="ok")]),
    )
    result = run(
        program_dir=tmp_path,
        models=pair,
        permission_mode=PermissionMode.NORMAL,
    )
    # Bright line denial must show up in the outcome counter.
    assert result.outcome.permissions_denied >= 1
