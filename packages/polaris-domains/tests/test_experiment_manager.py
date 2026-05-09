"""ExperimentManager tests (v2.3 P33 — ML domain wrapper)."""
from __future__ import annotations

import itertools

from polaris_domains.ml.experiment_manager import ExperimentManager
from polaris_skills.research import BranchConfig, NodeStatus, TreeNode
from polaris_skills.research.branch_and_prune import CommitVerdict


def _expander() -> object:
    counter = itertools.count(1)

    def _expand(parent: TreeNode) -> list[TreeNode]:
        if parent.depth >= 2:
            return []
        return [
            TreeNode(node_id=f"e-{next(counter)}", claim="child",
                     score=parent.score - 0.1)
        ]

    return _expand


def test_experiment_manager_explore_passes_through_to_controller() -> None:
    mgr = ExperimentManager(
        commit_evaluator=lambda _n: CommitVerdict(ok=True, bright_line=None, reason="ok"),
        expander=_expander(),
        config=BranchConfig(num_workers=1, max_steps=3),
    )
    outcome = mgr.explore(TreeNode(node_id="root", claim="root", score=1.0))
    assert len(outcome.committed) >= 1


def test_experiment_manager_pruning_carries_bright_line() -> None:
    mgr = ExperimentManager(
        commit_evaluator=lambda _n: CommitVerdict(
            ok=False, bright_line="BL-CITE-TRIANGULATION", reason="disagreement"
        ),
        expander=_expander(),
    )
    outcome = mgr.explore(TreeNode(node_id="root", claim="root", score=1.0))
    assert outcome.pruned
    assert outcome.pruned[0].extra["prune_bright_line"] == "BL-CITE-TRIANGULATION"
