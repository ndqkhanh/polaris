"""Polaris ResearchOps — block 12.

Phase 2 ships the lab notebook and budget primitives so the ML domain
shell has a place to record runs and burn rate. Phase 7c grows this
into the full ResearchOps surface (sponsor reports, collaborator
handoff, alerting).
"""
from __future__ import annotations

__version__ = "0.1.0"

from .alerts import BudgetAlert, check_budget
from .budget import BudgetCap, BudgetTracker
from .lab_notebook import LabNotebook, LabNotebookEntry, RunRecord
from .reports import HandoffPackage, SponsorReport, package_handoff, sponsor_report

__all__ = [
    "BudgetAlert",
    "BudgetCap",
    "BudgetTracker",
    "HandoffPackage",
    "LabNotebook",
    "LabNotebookEntry",
    "RunRecord",
    "SponsorReport",
    "__version__",
    "check_budget",
    "package_handoff",
    "sponsor_report",
]
