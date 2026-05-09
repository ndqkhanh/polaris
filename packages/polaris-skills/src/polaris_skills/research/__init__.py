"""Research-side skills (v2.3+).

Currently exposes:

* :class:`BranchAndPruneController` — Sakana-style best-first
  tree-search controller with ClaimGate-driven commit discipline (P33).
"""
from __future__ import annotations

from .branch_and_prune import (
    BranchAndPruneController,
    BranchConfig,
    BranchOutcome,
    CommitCheck,
    NodeStatus,
    TreeNode,
)

__all__ = [
    "BranchAndPruneController",
    "BranchConfig",
    "BranchOutcome",
    "CommitCheck",
    "NodeStatus",
    "TreeNode",
]
