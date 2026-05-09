"""ML domain shell — block 11 instance.

Public API:

    from polaris_domains.ml import (
        MLShell,
        ML_SHELL,
        DatasetLicenseGate,
        DatasetPIIGate,
        CompetitiveFairComparisonGate,
        DatasetLeakageGate,
    )
"""
from __future__ import annotations

from .gates import (
    CompetitiveFairComparisonGate,
    DatasetLeakageGate,
    DatasetLicenseGate,
    DatasetPIIGate,
)
from .shell import ML_SHELL, MLShell

__all__ = [
    "ML_SHELL",
    "CompetitiveFairComparisonGate",
    "DatasetLeakageGate",
    "DatasetLicenseGate",
    "DatasetPIIGate",
    "MLShell",
]
