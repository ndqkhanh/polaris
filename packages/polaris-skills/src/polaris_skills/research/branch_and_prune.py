"""Best-first tree-search experiment manager (v2.3 P33).

Sakana AI-Scientist-v2 ([arXiv 2504.08066](https://arxiv.org/abs/2504.08066))
governs experiment exploration with a Best-First MCTS over
experiment-program nodes; failed verifier checks prune branches,
successful nodes commit and expand. This module ports the controller
shape into Polaris with the v2.2 three-gate AND as the commit gate:
no node commits into the program graph until ClaimGate ×
AttributionAlignmentGate × TriangulationGate accepts every claim on
its path (BL-TREE-COMMIT).

The controller is workflow-agnostic: callers supply an *expander*
(produces children given a node's claim + evidence) and a *commit
check* (returns ``GateChainVerdict``). The controller owns budget
accounting (BL-TREE-COST), priority queue management, and prune
bookkeeping.
"""
from __future__ import annotations

import enum
import heapq
import itertools
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Iterable


_BRIGHT_LINE_COMMIT: str = "BL-TREE-COMMIT"
_BRIGHT_LINE_COST: str = "BL-TREE-COST"


class NodeStatus(str, enum.Enum):
    PENDING = "pending"
    COMMITTED = "committed"
    PRUNED = "pruned"


@dataclass
class TreeNode:
    """One node in the experiment-program tree."""

    node_id: str
    claim: str
    evidence_ids: tuple[str, ...] = ()
    parent_id: str | None = None
    children_ids: tuple[str, ...] = ()
    score: float = 0.0
    status: NodeStatus = NodeStatus.PENDING
    depth: int = 0
    extra: dict[str, Any] = field(default_factory=dict, compare=False)


@dataclass(frozen=True)
class CommitVerdict:
    """Caller-side commit verdict shape.

    Mirrors ``GateChainVerdict`` without the package dependency, so the
    controller does not import polaris-core. Callers wrap their
    ``GateChainVerdict`` into this trivially.
    """

    ok: bool
    bright_line: str | None
    reason: str


# Caller-supplied dependency types.
# - Expander: given a parent TreeNode, return ≤ num_workers children.
# - CommitCheck: given a TreeNode, return CommitVerdict.
Expander = Callable[[TreeNode], list[TreeNode]]
CommitCheck = Callable[[TreeNode], CommitVerdict]


@dataclass
class BranchConfig:
    """Shape of the v2.2 plan §3 P32 ``bfts_config.yaml`` analogue."""

    num_workers: int = 4              # max children per expansion
    max_steps: int = 32               # max total node visits
    debug_retry: int = 1              # retries per failing expansion
    cost_envelope: float = float("inf")   # arbitrary cost units; see BL-TREE-COST


@dataclass(frozen=True)
class BranchOutcome:
    """Result of one ``BranchAndPruneController.run`` call."""

    committed: tuple[TreeNode, ...]
    pruned: tuple[TreeNode, ...]
    pending: tuple[TreeNode, ...]
    steps_used: int
    cost_used: float
    bright_line: str | None = None
    reason: str = ""


class BranchAndPruneController:
    """Best-first MCTS-lite controller with ClaimGate-driven commit.

    Algorithm (deterministic by node priority):

    1. Push the root onto the priority queue with the root's score.
    2. Pop the highest-score node; run the commit check.
    3. On commit-check fail → mark node ``PRUNED`` (BL-TREE-COMMIT
       reason recorded), do NOT expand children, continue.
    4. On commit-check pass → mark ``COMMITTED``, run the expander,
       push each child onto the queue with its own score.
    5. Stop when (a) ``max_steps`` reached, (b) ``cost_envelope``
       exceeded (BL-TREE-COST), or (c) queue empty.

    Costs accumulate via ``cost_per_visit`` (default 1.0). Callers
    that want a real-cost envelope override ``cost_per_visit`` per
    expansion.
    """

    def __init__(
        self,
        expand: Expander,
        commit_check: CommitCheck,
        *,
        config: BranchConfig | None = None,
        cost_per_visit: float = 1.0,
    ) -> None:
        self._expand = expand
        self._commit = commit_check
        self._config = config or BranchConfig()
        self._cost_per_visit = float(cost_per_visit)

    def run(self, root: TreeNode) -> BranchOutcome:
        nodes: dict[str, TreeNode] = {root.node_id: root}
        # Use a counter for tie-breaking so heap order is deterministic.
        counter = itertools.count()
        # Negate score → max-heap.
        heap: list[tuple[float, int, str]] = [(-root.score, next(counter), root.node_id)]
        committed: list[TreeNode] = []
        pruned: list[TreeNode] = []
        steps = 0
        cost = 0.0
        bright_line: str | None = None
        reason = ""

        while heap:
            if steps >= self._config.max_steps:
                reason = f"max_steps={self._config.max_steps} reached"
                break
            if cost + self._cost_per_visit > self._config.cost_envelope:
                bright_line = _BRIGHT_LINE_COST
                reason = (
                    f"{_BRIGHT_LINE_COST}: cost {cost:.1f} + visit "
                    f"{self._cost_per_visit:.1f} would exceed envelope "
                    f"{self._config.cost_envelope:.1f}"
                )
                break
            _, _, node_id = heapq.heappop(heap)
            node = nodes[node_id]
            if node.status is not NodeStatus.PENDING:
                continue
            steps += 1
            cost += self._cost_per_visit
            verdict = self._commit(node)
            if not verdict.ok:
                node.status = NodeStatus.PRUNED
                node.extra["prune_reason"] = verdict.reason
                node.extra["prune_bright_line"] = verdict.bright_line or _BRIGHT_LINE_COMMIT
                pruned.append(node)
                continue
            node.status = NodeStatus.COMMITTED
            committed.append(node)
            children = list(self._expand(node))[: self._config.num_workers]
            child_ids: list[str] = []
            for child in children:
                # Stamp parent + depth invariant; preserve caller's id.
                child.parent_id = node.node_id
                child.depth = node.depth + 1
                nodes[child.node_id] = child
                heapq.heappush(heap, (-child.score, next(counter), child.node_id))
                child_ids.append(child.node_id)
            node.children_ids = tuple(child_ids)
        pending = [n for n in nodes.values() if n.status is NodeStatus.PENDING]
        return BranchOutcome(
            committed=tuple(committed),
            pruned=tuple(pruned),
            pending=tuple(pending),
            steps_used=steps,
            cost_used=cost,
            bright_line=bright_line,
            reason=reason,
        )


def make_id_factory(prefix: str = "n") -> Callable[[], str]:
    """Helper for tests / callers wanting deterministic node ids."""
    counter = itertools.count()

    def _factory() -> str:
        return f"{prefix}-{next(counter)}-{int(time.time() * 1000)}"

    return _factory


__all__ = [
    "BranchAndPruneController",
    "BranchConfig",
    "BranchOutcome",
    "CommitCheck",
    "CommitVerdict",
    "Expander",
    "NodeStatus",
    "TreeNode",
    "make_id_factory",
]
