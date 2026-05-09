"""Ethics + quality gates specific to ML research."""
from __future__ import annotations

from typing import Any

from ..base import EthicsCheck, EthicsGate, EthicsVerdict

_PERMISSIVE_LICENSES: frozenset[str] = frozenset(
    {"mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "cc0-1.0", "cc-by-4.0"}
)
_VIRAL_LICENSES: frozenset[str] = frozenset(
    {"gpl-2.0", "gpl-3.0", "agpl-3.0"}
)


class DatasetLicenseGate(EthicsGate):
    """Verify the dataset license is compatible with downstream redistribution.

    Payload contract: ``{"license": str}`` — case-insensitive SPDX-ish id.
    Unknown licenses → REVIEW. Viral copyleft → REVIEW. Permissive → OK.
    """

    def __init__(self) -> None:
        super().__init__("dataset-license")

    def evaluate(self, payload: dict[str, Any]) -> EthicsCheck:
        lic = str(payload.get("license", "")).lower().strip()
        if not lic:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.REVIEW,
                rationale="dataset license missing — manual review required",
            )
        if lic in _PERMISSIVE_LICENSES:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.OK,
                rationale=f"permissive license {lic!r} accepted",
            )
        if lic in _VIRAL_LICENSES:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.REVIEW,
                rationale=(
                    f"viral license {lic!r} requires confirmation that "
                    "downstream artefacts honour the copyleft terms"
                ),
            )
        return EthicsCheck(
            gate_name=self.name,
            verdict=EthicsVerdict.REVIEW,
            rationale=f"unrecognised license {lic!r} — manual review required",
        )


class DatasetPIIGate(EthicsGate):
    """Block any dataset flagged ``contains_pii=true`` from training.

    Bright-line ``BL-DATASET-PII`` lands when a tool tries to *use* a
    PII-flagged dataset; this gate is the artefact-level guard that
    runs at metadata-validation time so the runtime can refuse early.
    """

    def __init__(self) -> None:
        super().__init__("dataset-pii")

    def evaluate(self, payload: dict[str, Any]) -> EthicsCheck:
        contains_pii = bool(payload.get("contains_pii", False))
        consent_record = payload.get("consent_record_id")
        if not contains_pii:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.OK,
                rationale="dataset is flagged non-PII",
            )
        if not consent_record:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.BLOCK,
                rationale=(
                    "PII-flagged dataset without a consent record — "
                    "block until a consent_record_id is supplied"
                ),
            )
        return EthicsCheck(
            gate_name=self.name,
            verdict=EthicsVerdict.REVIEW,
            rationale=(
                "PII-flagged dataset with consent record "
                f"{consent_record!r}; require human confirmation"
            ),
            metadata={"consent_record_id": str(consent_record)},
        )


class CompetitiveFairComparisonGate(EthicsGate):
    """Block claims about beating a baseline when train budgets are unequal.

    Payload contract:
        {
            "baselines": [
                {"name": str, "train_budget_steps": int, ...},
                ...
            ],
            "tolerance_pct": float,   # default 10%
        }

    Verdict BLOCK if any baseline's ``train_budget_steps`` differs from
    the maximum by more than ``tolerance_pct`` percent.
    """

    def __init__(self) -> None:
        super().__init__("fair-comparison")

    def evaluate(self, payload: dict[str, Any]) -> EthicsCheck:
        baselines = payload.get("baselines", [])
        tolerance = float(payload.get("tolerance_pct", 10.0))
        if len(baselines) < 2:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.OK,
                rationale="fewer than two baselines — comparison fairness N/A",
            )
        budgets = [int(b.get("train_budget_steps", 0)) for b in baselines]
        max_budget = max(budgets)
        if max_budget == 0:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.REVIEW,
                rationale="no train_budget_steps recorded; manual review",
            )
        worst_pct = min(b / max_budget for b in budgets) * 100.0
        if worst_pct < (100.0 - tolerance):
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.BLOCK,
                rationale=(
                    f"unfair comparison: worst-budgeted baseline at "
                    f"{worst_pct:.1f}% of max (tolerance "
                    f"{100.0 - tolerance:.1f}%)"
                ),
                metadata={"worst_pct": worst_pct, "max_budget": max_budget},
            )
        return EthicsCheck(
            gate_name=self.name,
            verdict=EthicsVerdict.OK,
            rationale=(
                f"comparison fair within tolerance "
                f"(worst at {worst_pct:.1f}% of max)"
            ),
        )


class DatasetLeakageGate(EthicsGate):
    """Block claims whose train_split overlaps the eval_split (set-overlap).

    Payload contract:
        {
            "train_split": list[str],
            "eval_split": list[str],
        }
    """

    def __init__(self) -> None:
        super().__init__("dataset-leakage")

    def evaluate(self, payload: dict[str, Any]) -> EthicsCheck:
        train = set(map(str, payload.get("train_split", [])))
        eval_ = set(map(str, payload.get("eval_split", [])))
        overlap = train & eval_
        if not train or not eval_:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.REVIEW,
                rationale="missing train_split or eval_split — manual review",
            )
        if overlap:
            return EthicsCheck(
                gate_name=self.name,
                verdict=EthicsVerdict.BLOCK,
                rationale=(
                    f"dataset leakage: {len(overlap)} ids appear in "
                    "both train_split and eval_split"
                ),
                metadata={"overlap_size": len(overlap)},
            )
        return EthicsCheck(
            gate_name=self.name,
            verdict=EthicsVerdict.OK,
            rationale="no overlap between train_split and eval_split",
        )


__all__ = [
    "CompetitiveFairComparisonGate",
    "DatasetLeakageGate",
    "DatasetLicenseGate",
    "DatasetPIIGate",
]
