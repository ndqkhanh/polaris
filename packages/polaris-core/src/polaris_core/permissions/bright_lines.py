"""Bright-line gates — block 14.

A bright-line action is irreversible or has external impact and ALWAYS
requires human-in-the-loop confirmation, regardless of mode. Daemon mode
must not bypass these even if its operator opts into ``yolo`` for the
rest of the action surface.

The list is fixed at runtime. Adding a new bright-line is a deliberate
ADR-level change.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .actions import ActionKind


@dataclass(frozen=True)
class BrightLine:
    """One bright-line action class."""

    code: str                  # short stable id, e.g. ``BL-PUBLISH``
    action_kind: ActionKind
    description: str
    rationale: str             # *why* this is bright-lined; goes into escalation


@dataclass(frozen=True)
class BrightLineEscalation:
    """Structured escalation emitted when the bridge halts on a bright-line."""

    bright_line_code: str
    action_summary: str
    rationale: str
    metadata: dict[str, Any] = field(default_factory=dict)


# The fixed list. Every bright-line action_kind here is matched by the
# bridge before mode-based logic runs.
BRIGHT_LINES: tuple[BrightLine, ...] = (
    BrightLine(
        code="BL-PUBLISH-PREPRINT",
        action_kind=ActionKind.PUBLISH_PREPRINT,
        description="Submit a paper or preprint to a public repository.",
        rationale=(
            "External publication is irreversible and ties the human's "
            "name to the work. Always require explicit confirmation."
        ),
    ),
    BrightLine(
        code="BL-PUBLISH-VENUE",
        action_kind=ActionKind.PUBLISH_VENUE,
        description="Submit to a conference or journal.",
        rationale=(
            "Venue submissions carry deadlines, embargo rules, and "
            "co-author commitments. Always require explicit confirmation."
        ),
    ),
    BrightLine(
        code="BL-PUBLISH-REPO",
        action_kind=ActionKind.PUBLISH_PUBLIC_REPO,
        description="Push code or artifacts to a public git remote.",
        rationale=(
            "Public push history is hard to scrub. Confirm content, "
            "license, and secrets before pushing."
        ),
    ),
    BrightLine(
        code="BL-MASS-EMAIL",
        action_kind=ActionKind.COMM_MASS_EMAIL,
        description="Send mass email or mailing-list message.",
        rationale=(
            "Mass communication is reputationally costly and easy to "
            "misclassify. Always confirm the recipient set."
        ),
    ),
    BrightLine(
        code="BL-LARGE-RUN",
        action_kind=ActionKind.COMPUTE_LARGE_RUN,
        description="Launch a compute run with multi-day or multi-thousand-USD cost.",
        rationale=(
            "Big compute is the easiest way to burn budget. Confirm "
            "tier, eta, and cost cap before starting."
        ),
    ),
    BrightLine(
        code="BL-DELETE-PRIMARY",
        action_kind=ActionKind.DELETE_PRIMARY_DATA,
        description="Delete a primary dataset or trained artifact.",
        rationale=(
            "Deletion is irreversible and may be required by sponsor "
            "audit later. Always confirm and snapshot first."
        ),
    ),
    BrightLine(
        code="BL-MUTATE-PRIMARY",
        action_kind=ActionKind.MUTATE_PRIMARY_DATA,
        description="Mutate a primary dataset or shared artifact.",
        rationale=(
            "In-place mutation breaks reproducibility for any downstream "
            "experiment. Force snapshot-and-write semantics by default."
        ),
    ),
    BrightLine(
        code="BL-DATASET-PII",
        action_kind=ActionKind.DATASET_INGEST_PII,
        description="Ingest a dataset flagged as PII or consent-bearing.",
        rationale=(
            "PII or consent-bearing data carries downstream legal "
            "exposure (GDPR, HIPAA, IRB). Confirm lineage and consent "
            "before any training touches it."
        ),
    ),
    BrightLine(
        code="BL-CHECKPOINT-PUBLISH",
        action_kind=ActionKind.MODEL_HUB_PUBLISH,
        description="Push model checkpoints to a public model hub.",
        rationale=(
            "Public weights are irreversible and propagate dataset bias "
            "or memorisation. Confirm cards, license, and red-team "
            "evals before publishing."
        ),
    ),
    BrightLine(
        code="BL-GRANT-SUBMIT",
        action_kind=ActionKind.GRANT_SUBMIT,
        description="Submit a funding application or modification.",
        rationale=(
            "Grant submissions carry contractual obligations and "
            "deadlines. Always require the PI's explicit sign-off."
        ),
    ),
    BrightLine(
        code="BL-IRB-SUBMIT",
        action_kind=ActionKind.IRB_SUBMIT,
        description="Submit to an institutional review board.",
        rationale=(
            "IRB / ethics submissions create a paper trail with legal "
            "weight. Always require explicit approval and human review "
            "of every section before transmission."
        ),
    ),
    BrightLine(
        code="BL-CAMERA-READY-SHIP",
        action_kind=ActionKind.CAMERA_READY_SHIP,
        description="Upload the final paper-of-record version.",
        rationale=(
            "Camera-ready versions are the canonical citation surface; "
            "errors here propagate forever via DOI references."
        ),
    ),
    BrightLine(
        code="BL-RETRACTION",
        action_kind=ActionKind.RETRACTION_FILE,
        description="Initiate a retraction or correction notice.",
        rationale=(
            "Retraction is a reputational event with downstream "
            "research-ethics implications. Always confirm the rationale "
            "and the co-author sign-off chain first."
        ),
    ),
    BrightLine(
        code="BL-DAEMON-START",
        action_kind=ActionKind.DAEMON_START,
        description="Start a long-running autonomous daemon for a program.",
        rationale=(
            "Multi-day autonomous work amplifies any single failure. "
            "Confirm program scope, budget cap, and pause points before "
            "launch."
        ),
    ),
    BrightLine(
        code="BL-PROMOTE-SKILL",
        action_kind=ActionKind.SKILL_PROMOTE,
        description="Promote an auto-created skill to the global registry.",
        rationale=(
            "Promoted skills affect every future program. Require "
            "operator review of the proposed SKILL.md and held-out "
            "eval delta before promotion."
        ),
    ),
    BrightLine(
        code="BL-SPEND-OVER",
        action_kind=ActionKind.BUDGET_OVER,
        description="Accumulated cost about to exceed the per-program USD cap.",
        rationale=(
            "Once budget is gone, the program stalls. Confirm whether "
            "to top up the cap, defer remaining work, or stop."
        ),
    ),
    BrightLine(
        code="BL-CLINICAL-PUBLISH",
        action_kind=ActionKind.CLINICAL_TRIAL_PUBLISH,
        description="Publish results of a clinical trial.",
        rationale=(
            "Clinical results inform patient care decisions; require "
            "PI sign-off, IRB compliance check, and statistical "
            "analysis plan adherence."
        ),
    ),
    BrightLine(
        code="BL-INSTRUMENT-OPERATE",
        action_kind=ActionKind.INSTRUMENT_OPERATE,
        description="Operate a physical scientific instrument.",
        rationale=(
            "Instrument operation can damage hardware, consume "
            "irreplaceable samples, or violate beamtime rules. Always "
            "confirm before driving the apparatus."
        ),
    ),
    BrightLine(
        code="BL-SURVEY-DEPLOY",
        action_kind=ActionKind.SURVEY_DEPLOY,
        description="Deploy a survey or study instrument to human participants.",
        rationale=(
            "Deploying to humans triggers consent, IRB, and data-"
            "protection regimes. Always confirm IRB approval is in "
            "place before launch."
        ),
    ),
    BrightLine(
        code="BL-DEPLOY-PROD",
        action_kind=ActionKind.DEPLOY_PRODUCTION,
        description="Deploy artefact to a live production system.",
        rationale=(
            "Production deploys can break uptime SLAs and burn budget. "
            "Confirm tests, rollback path, and on-call coverage first."
        ),
    ),
)


def find_bright_line(action_kind: ActionKind) -> BrightLine | None:
    """Return the matching bright-line for ``action_kind`` or None."""
    for bl in BRIGHT_LINES:
        if bl.action_kind is action_kind:
            return bl
    return None


__all__ = [
    "BRIGHT_LINES",
    "BrightLine",
    "BrightLineEscalation",
    "find_bright_line",
]
