"""Tree-search controller tests (v2.3 P33)."""
from __future__ import annotations

import itertools

from polaris_skills.research import (
    BranchAndPruneController,
    BranchConfig,
    NodeStatus,
    TreeNode,
)
from polaris_skills.research.branch_and_prune import CommitVerdict


def _passing_verdict(_node: TreeNode) -> CommitVerdict:
    return CommitVerdict(ok=True, bright_line=None, reason="ok")


def _failing_verdict(_node: TreeNode) -> CommitVerdict:
    return CommitVerdict(ok=False, bright_line="BL-CITE-ATTRIBUTION", reason="bad")


def _expander_factory(depth_cap: int):
    counter = itertools.count(1)

    def _expand(parent: TreeNode) -> list[TreeNode]:
        if parent.depth >= depth_cap:
            return []
        out: list[TreeNode] = []
        for _ in range(2):                             # 2 children per parent
            cid = f"n-{next(counter)}"
            out.append(TreeNode(node_id=cid, claim=f"child of {parent.node_id}",
                                score=parent.score - 0.1))
        return out

    return _expand


def test_root_only_when_expander_returns_no_children() -> None:
    root = TreeNode(node_id="root", claim="root", score=1.0)
    controller = BranchAndPruneController(
        expand=lambda _n: [],
        commit_check=_passing_verdict,
    )
    outcome = controller.run(root)
    assert len(outcome.committed) == 1
    assert outcome.committed[0].node_id == "root"
    assert outcome.committed[0].status is NodeStatus.COMMITTED


def test_failed_commit_prunes_and_does_not_expand() -> None:
    root = TreeNode(node_id="root", claim="root", score=1.0)
    expand = _expander_factory(depth_cap=3)
    controller = BranchAndPruneController(
        expand=expand,
        commit_check=_failing_verdict,
    )
    outcome = controller.run(root)
    assert len(outcome.pruned) == 1
    assert outcome.pruned[0].node_id == "root"
    assert outcome.pruned[0].extra["prune_bright_line"] == "BL-CITE-ATTRIBUTION"
    assert len(outcome.committed) == 0


def test_best_first_tree_expands_until_max_steps() -> None:
    root = TreeNode(node_id="root", claim="root", score=1.0)
    expand = _expander_factory(depth_cap=10)
    controller = BranchAndPruneController(
        expand=expand,
        commit_check=_passing_verdict,
        config=BranchConfig(num_workers=2, max_steps=5),
    )
    outcome = controller.run(root)
    assert outcome.steps_used == 5
    assert len(outcome.committed) == 5
    # Committed nodes preserve parent linkage.
    by_id = {n.node_id: n for n in outcome.committed}
    for n in outcome.committed:
        if n.parent_id:
            assert n.parent_id in by_id


def test_cost_envelope_trips_BL_TREE_COST() -> None:
    root = TreeNode(node_id="root", claim="root", score=1.0)
    expand = _expander_factory(depth_cap=10)
    controller = BranchAndPruneController(
        expand=expand,
        commit_check=_passing_verdict,
        config=BranchConfig(num_workers=2, max_steps=100, cost_envelope=2.5),
        cost_per_visit=1.0,
    )
    outcome = controller.run(root)
    assert outcome.bright_line == "BL-TREE-COST"
    # Cost stops the loop *before* the visit that would exceed the
    # envelope; with cost_per_visit=1.0 and envelope=2.5, two visits
    # complete and the third is refused.
    assert outcome.cost_used == 2.0


def test_priority_picks_highest_score_first() -> None:
    """A higher-score child should commit before a lower-score sibling."""

    def expand(parent: TreeNode) -> list[TreeNode]:
        if parent.node_id != "root":
            return []
        return [
            TreeNode(node_id="hi", claim="hi", score=10.0),
            TreeNode(node_id="lo", claim="lo", score=1.0),
        ]

    root = TreeNode(node_id="root", claim="root", score=100.0)
    controller = BranchAndPruneController(
        expand=expand, commit_check=_passing_verdict,
        config=BranchConfig(num_workers=2, max_steps=3),
    )
    outcome = controller.run(root)
    ids = [n.node_id for n in outcome.committed]
    assert ids == ["root", "hi", "lo"]


def test_children_inherit_parent_id_and_depth() -> None:
    root = TreeNode(node_id="root", claim="root", score=1.0)
    expand = _expander_factory(depth_cap=2)
    controller = BranchAndPruneController(
        expand=expand, commit_check=_passing_verdict,
        config=BranchConfig(num_workers=2, max_steps=10),
    )
    outcome = controller.run(root)
    # Root committed; its children carry parent_id = "root" and depth = 1.
    children_of_root = [n for n in outcome.committed if n.parent_id == "root"]
    assert len(children_of_root) == 2
    assert all(c.depth == 1 for c in children_of_root)
