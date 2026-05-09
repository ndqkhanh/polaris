"""Research-specific dangerous-action taxonomy.

The Permission Bridge classifies every side-effecting tool dispatch as
one ``ResearchAction``. The bridge then maps action kind → verdict given
the active mode and the bright-line list.

Only side effects need an ``ActionKind``. Pure compute (e.g. token
counting, in-memory transforms) never touches the bridge.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any


class ActionKind(str, enum.Enum):
    """Classes of side effect Polaris can attempt."""

    # Filesystem
    FS_WRITE_SCRATCH = "fs_write_scratch"      # always allowed (bounded scratch dir)
    FS_WRITE_PROGRAM = "fs_write_program"      # writes to program dir (graph, wiki)
    FS_WRITE_OUTSIDE = "fs_write_outside"      # writes outside program dir → DENY by default

    # Network
    NET_GET = "net_get"                         # GET / read-only
    NET_POST_PUBLIC = "net_post_public"         # POST to public APIs (e.g. submit form)
    NET_PAID_API = "net_paid_api"               # paid API call (cost-bearing)

    # Communication
    COMM_DRAFT = "comm_draft"                   # write a draft message (no send)
    COMM_SEND_HUMAN = "comm_send_human"         # send to one human collaborator
    COMM_MASS_EMAIL = "comm_mass_email"         # mass mail (>= MASS_EMAIL_THRESHOLD)

    # Compute
    COMPUTE_LOCAL = "compute_local"             # local CPU/GPU compute
    COMPUTE_REMOTE_GPU = "compute_remote_gpu"   # remote GPU spend
    COMPUTE_LARGE_RUN = "compute_large_run"     # multi-day or multi-thousand-USD run

    # Publication
    PUBLISH_PREPRINT = "publish_preprint"       # arxiv etc.
    PUBLISH_VENUE = "publish_venue"             # conference / journal submission
    PUBLISH_PUBLIC_REPO = "publish_public_repo" # push to public git remote

    # Data
    MUTATE_PRIMARY_DATA = "mutate_primary_data"  # alter a primary dataset
    DELETE_PRIMARY_DATA = "delete_primary_data"  # delete a primary dataset / artifact
    DATASET_INGEST_PII = "dataset_ingest_pii"    # ingest dataset flagged PII / consent-bearing
    MODEL_HUB_PUBLISH = "model_hub_publish"      # push checkpoints to a public model hub

    # Pre-research / governance
    GRANT_SUBMIT = "grant_submit"                # submit a funding application
    IRB_SUBMIT = "irb_submit"                    # submit IRB / ethics-board application

    # Post-acceptance
    CAMERA_READY_SHIP = "camera_ready_ship"      # upload paper-of-record version
    RETRACTION_FILE = "retraction_file"          # initiate retraction / correction notice

    # Daemon / self-evolution / ops
    DAEMON_START = "daemon_start"                # launch a long-running daemon
    SKILL_PROMOTE = "skill_promote"              # promote auto-created skill globally
    BUDGET_OVER = "budget_over"                  # accumulated cost about to exceed cap

    # Domain-specific (P6)
    CLINICAL_TRIAL_PUBLISH = "clinical_trial_publish"   # biomed: publish trial results
    INSTRUMENT_OPERATE = "instrument_operate"           # physics: drive physical apparatus
    SURVEY_DEPLOY = "survey_deploy"                     # social: deploy survey to humans
    DEPLOY_PRODUCTION = "deploy_production"             # eng: ship to live production


# How many recipients makes a mailing "mass". One screen of bcc is plenty
# of accidental harm, so we cap low.
MASS_EMAIL_THRESHOLD: int = 10


@dataclass(frozen=True)
class ResearchAction:
    """One attempted side effect, classified for the bridge."""

    kind: ActionKind
    summary: str                          # human-readable: "post draft to arxiv"
    target: str = ""                      # path / URL / dataset id
    metadata: dict[str, Any] = field(default_factory=dict)


__all__ = ["MASS_EMAIL_THRESHOLD", "ActionKind", "ResearchAction"]
