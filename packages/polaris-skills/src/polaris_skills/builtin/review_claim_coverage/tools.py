"""Re-export the claim-coverage tool from the shared drafting toolkit."""
from __future__ import annotations

from ..draft_preprint.tools import (  # noqa: F401
    DraftWorkspace,
    ReviewClaimCoverageTool,
    get_workspace,
    set_workspace,
)
