"""ExperimentManager — ML domain wrapper around the tree-search controller.

Binds :class:`BranchAndPruneController` (P33) to Polaris's ML domain
shell. The manager:

* Translates ML experiment ideas into ``TreeNode`` claims.
* Wraps the v2.2 ``gate_chain`` as the commit check.
* Caps expansion at the program's budget envelope.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from polaris_skills.research import (
    BranchAndPruneController,
    BranchConfig,
    BranchOutcome,
    NodeStatus,
    TreeNode,
)
from polaris_skills.research.branch_and_prune import CommitVerdict, Expander


@dataclass
class ExperimentManager:
    """Domain-shell wrapper.

    ``commit_evaluator`` is the caller's adapter that converts
    ``TreeNode`` → ``GateChainVerdict`` → ``CommitVerdict``. Tests
    inject a stub; production wires the real
    ``polaris_core.permissions.gates.gate_chain``.
    """

    commit_evaluator: Callable[[TreeNode], CommitVerdict]
    expander: Expander
    config: BranchConfig = field(default_factory=BranchConfig)
    cost_per_visit: float = 1.0

    def explore(self, root: TreeNode) -> BranchOutcome:
        controller = BranchAndPruneController(
            expand=self.expander,
            commit_check=self.commit_evaluator,
            config=self.config,
            cost_per_visit=self.cost_per_visit,
        )
        return controller.run(root)


__all__ = ["ExperimentManager"]
