"""Controlled faults and clean-rebuild parity for daily recovery."""

import csv
import json
import time
from datetime import date
from pathlib import Path

import duckdb
import pytest

from devtools.recovery_check import compare, rebuild, seed
from ingestion.sources import FILES
from orchestration import pipeline
from orchestration.__main__ import run
from orchestration.diagnostics import check_items
from orchestration.pipeline import Batch
from orchestration.publication import current
from orchestration.recovery import hashes
from simulator.fixtures import write_fixture
from simulator.replay import replay

A, B, C = (date(2018, 1, i) for i in (1, 2, 3))


@pytest.fixture
def clean(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("RUNTIME__DLTHUB_TELEMETRY", "false")
    monkeypatch.setenv("DAGSTER_DISABLE_TELEMETRY", "1")
    write_fixture(tmp_path / "source", A, 3)
    replay(tmp_path / "source", tmp_path / "clean", A, 3, 42, "clean")
    return tmp_path / "clean/data/landing"


def test_retry_exhaustion(clean: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    waits: list[int] = []
    attempts: list[Path] = []
    root = tmp_path / "out"

    def fail(batch: Batch) -> None:
        attempts.append(batch.target)
        raise TimeoutError

    monkeypatch.setattr(Batch, "ingest", fail)
    monkeypatch.setattr(time, "sleep", waits.append)
    with pytest.raises(TimeoutError):
        Batch(A, clean / str(A), root).run()
    assert waits == [1, 2]
    assert len(set(attempts)) == 3
    assert current(root) is None
    incident = root / "incidents" / (root / "LAST_FAILURE").read_text()
    assert json.loads((incident / "status.json").read_text()) == {"status": "FAILED", "attempts": 3}
    assert not (incident / "quarantine").exists()


def test_rejected_correction_keeps_original(clean: Path, tmp_path: Path) -> None:
    root = tmp_path / "out"
    replay(tmp_path / "source", tmp_path / "bad", A, 2, 42, "drift")
    bad = tmp_path / "bad/data/landing" / str(B)
    with pytest.raises(ValueError, match="header"):
        Batch(B, bad, root).run()
    original = (root / "LAST_FAILURE").read_text()
    incident = root / "incidents" / original
    saved = incident / "quarantine"
    before = hashes(bad)
    assert hashes(saved) == before
    assert json.loads((saved / "manifest.json").read_text())["sha256"] == before
    assert json.loads((incident / "status.json").read_text()) == {
        "status": "QUARANTINED",
        "attempts": 1,
    }
    with pytest.raises(ValueError, match="Evaluator"):
        Batch(B, tmp_path / "bad/data/ground_truth/run" / str(B), root, correction=True).run()
    with pytest.raises(ValueError, match="Wrong purchase"):
        Batch(B, clean / str(A), root, correction=True).run()
    assert current(root) is None
    assert (root / "open" / str(B)).read_text() == original
    assert hashes(saved) == before


def test_recover_and_late_arrival(
    clean: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    baseline = tmp_path / "baseline"
    # Lose the receipt write immediately after a successful promotion.
    # Restart must see the new complete generation and must not retry it.
    with monkeypatch.context() as patch:

        def crash(*args: object) -> None:
            raise InterruptedError("after promotion")

        patch.setattr(pipeline, "receipt", crash)
        with pytest.raises(InterruptedError, match="after promotion"):
            Batch(A, clean / str(A), baseline).run()
    assert not (baseline / "LAST_FAILURE").exists()
    first = current(baseline)
    assert first
    reference = rebuild(clean, tmp_path / "ref", [A, B])
    roots = []
    replay(tmp_path / "source", tmp_path / "bad", A, 2, 42, "drift")
    for engine in ("cli", "dagster"):
        root = tmp_path / engine
        roots.append(root)
        seed(root, first)
        with pytest.raises(ValueError, match="header"):
            Batch(B, tmp_path / "bad/data/landing" / str(B), root).run()
        incident = (root / "LAST_FAILURE").read_text()
        last_good = current(root)
        with pytest.raises(ValueError, match="Wrong purchase"):
            Batch(B, clean / str(A), root, correction=True).run()
        assert current(root) == last_good
        correction = Batch(B, clean / str(B), root, correction=True)
        run(correction, engine)
        restored = current(root)
        assert restored
        receipt = json.loads(
            (root / "receipts" / ((root / "LAST_RECEIPT").read_text() + ".json")).read_text()
        )
        assert receipt["incident"] == incident
        assert receipt["status"] == "RECOVERED"
        assert receipt["lag_days"] == 0
        assert compare(root, reference) == 19
        run(correction, engine)
        assert current(root) == restored
        assert compare(root, reference) == 19

    # Simulate an interruption after loading Raw. The next attempt must rebuild
    # from the verified generation without appending the failed batch twice.
    original = check_items
    attempts = []

    def interrupted(folder: Path, key: str) -> None:
        attempts.append(folder)
        if len(attempts) == 1:
            raise InterruptedError
        original(folder, key)

    with monkeypatch.context() as patch:
        patch.setattr(pipeline, "check_items", interrupted)
        Batch(C, clean / str(C), roots[0]).run()
    assert len(attempts) == 2
    receipt_id = (roots[0] / "LAST_RECEIPT").read_text()
    assert json.loads((roots[0] / "receipts" / f"{receipt_id}.json").read_text())["attempts"] == 2
    run(Batch(C, clean / str(C), roots[1]), "dagster")
    with (clean / str(B) / FILES["order_items"]).open("a", encoding="utf8", newline="") as stream:
        csv.writer(stream).writerow([f"{B}-0", 2, "p", "s", f"{B} 00:15:00", "5.00", "1.00"])
    final = rebuild(clean, tmp_path / "ref3", [A, B, C])
    for engine, root in zip(("cli", "dagster"), roots, strict=True):
        correction = Batch(B, clean / str(B), root, correction=True)
        run(correction, engine)
        updated = current(root)
        assert updated
        run(correction, engine)
        assert current(root) == updated
        assert compare(root, final) == 19
        with duckdb.connect(str(updated / "warehouse.duckdb"), read_only=True) as db:
            assert db.execute("""
                select purchase_day, gmv, order_count from fct_daily_state_kpis order by 1
            """).fetchall() == [(A, 100, 10), (B, 105, 10), (C, 100, 10)]
