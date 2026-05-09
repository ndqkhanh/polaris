"""Cross-model invariant check — block 17.

Walks a program's provenance ledger and asserts: for every claim with
an attached verdict, the reviewer recorded in the verdict came from a
different family than the emitter recorded on the claim.

The invariant requires a small registry mapping ``model_id ->
family_tag``. Callers provide it; the runtime keeps no global state
about provider catalogs (that is an operations concern, block 13).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from polaris_core.memory import ProvenanceLedger


class CrossModelInvariantViolation(RuntimeError):
    """Raised by ``check_cross_model_invariant`` for caller convenience.

    The harness function returns a structured report rather than raise,
    but call sites that prefer fail-loud can wrap the report.
    """


@dataclass(frozen=True)
class _Violation:
    claim_id: str
    emitter_model_id: str
    emitter_family: str
    reviewer_model_id: str
    reviewer_family: str

    def to_dict(self) -> dict:
        return {
            "claim_id": self.claim_id,
            "emitter_model_id": self.emitter_model_id,
            "emitter_family": self.emitter_family,
            "reviewer_model_id": self.reviewer_model_id,
            "reviewer_family": self.reviewer_family,
        }


@dataclass(frozen=True)
class InvariantReport:
    """Result of ``check_cross_model_invariant``."""

    checked_claims: int
    audited_claims: int
    violations: tuple[_Violation, ...]
    passed: bool


def check_cross_model_invariant(
    program_dir: Path | str,
    *,
    model_family_index: dict[str, str],
) -> InvariantReport:
    """Read the program's provenance ledger and check the invariant.

    ``model_family_index`` maps ``model_id`` to a ``family`` string
    (``"anthropic"``, ``"openai"``, etc). Unknown ids are reported as
    ``"unknown"`` and never satisfy the invariant — this errs on the
    safe side: if you can't prove cross-family, treat it as a violation.
    """
    ledger = ProvenanceLedger(program_dir)
    violations: list[_Violation] = []
    audited = 0
    for claim in ledger.all():
        if claim.verdict is None:
            continue
        audited += 1
        reviewer_id = str(claim.verdict.get("reviewer_model_id", ""))
        emitter_family = model_family_index.get(claim.emitted_by, "unknown")
        reviewer_family = model_family_index.get(reviewer_id, "unknown")
        if (
            emitter_family == "unknown"
            or reviewer_family == "unknown"
            or emitter_family == reviewer_family
        ):
            violations.append(
                _Violation(
                    claim_id=claim.claim_id,
                    emitter_model_id=claim.emitted_by,
                    emitter_family=emitter_family,
                    reviewer_model_id=reviewer_id,
                    reviewer_family=reviewer_family,
                )
            )
    return InvariantReport(
        checked_claims=len(ledger),
        audited_claims=audited,
        violations=tuple(violations),
        passed=len(violations) == 0,
    )


__all__ = [
    "CrossModelInvariantViolation",
    "InvariantReport",
    "check_cross_model_invariant",
]
