"""Phase 2: lab notebook tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_ops import LabNotebook


def test_open_run_creates_entry_and_persists(tmp_path: Path) -> None:
    nb = LabNotebook(tmp_path)
    record = nb.open_run("run-1", recipe={"lr": 0.001, "epochs": 3})
    assert nb.has("run-1")
    assert record.recipe == {"lr": 0.001, "epochs": 3}
    assert record.ended_ts is None
    assert nb.path.exists()


def test_open_run_duplicate_raises(tmp_path: Path) -> None:
    nb = LabNotebook(tmp_path)
    nb.open_run("run-1", recipe={"x": 1})
    with pytest.raises(ValueError):
        nb.open_run("run-1", recipe={"x": 2})


def test_close_run_records_metrics_and_artefacts(tmp_path: Path) -> None:
    nb = LabNotebook(tmp_path)
    nb.open_run("run-1", recipe={"lr": 0.001})
    entry = nb.close_run(
        "run-1",
        metrics={"acc": 0.91},
        artefact_hashes={"weights": "sha256:abc"},
        summary="great run",
    )
    assert entry.record.metrics["acc"] == pytest.approx(0.91)
    assert entry.record.artefact_hashes["weights"] == "sha256:abc"
    assert entry.record.ended_ts is not None
    assert entry.summary == "great run"


def test_close_unknown_run_raises(tmp_path: Path) -> None:
    nb = LabNotebook(tmp_path)
    with pytest.raises(KeyError):
        nb.close_run("missing", metrics={"x": 1})


def test_metrics_for_returns_copy(tmp_path: Path) -> None:
    nb = LabNotebook(tmp_path)
    nb.open_run("r", recipe={"x": 1})
    nb.close_run("r", metrics={"acc": 0.5})
    metrics = nb.metrics_for("r")
    metrics["acc"] = 0.0
    assert nb.metrics_for("r")["acc"] == pytest.approx(0.5)


def test_recipe_hash_is_deterministic(tmp_path: Path) -> None:
    nb = LabNotebook(tmp_path)
    r1 = nb.open_run("a", recipe={"lr": 0.001, "epochs": 3})
    nb.close_run("a", metrics={"acc": 0.9})
    nb2 = LabNotebook(tmp_path / "other")
    r2 = nb2.open_run("a", recipe={"epochs": 3, "lr": 0.001})  # different key order
    assert r1.recipe_hash == r2.recipe_hash


def test_notebook_replays_from_disk(tmp_path: Path) -> None:
    nb1 = LabNotebook(tmp_path)
    nb1.open_run("r", recipe={"x": 1})
    nb1.close_run("r", metrics={"acc": 0.7})
    nb2 = LabNotebook(tmp_path)
    assert nb2.has("r")
    assert nb2.get("r").record.metrics["acc"] == pytest.approx(0.7)
