"""Re-export the anonymity tool from the shared drafting toolkit."""
from __future__ import annotations

from ..draft_preprint.tools import (  # noqa: F401
    DraftWorkspace,
    ReviewAnonymityTool,
    get_workspace,
    set_workspace,
)
