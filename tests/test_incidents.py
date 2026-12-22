"""Exercise the publication boundary without exposing labels to the investigator."""

import json
from datetime import date
from pathlib import Path

import duckdb
import pytest
from dlt.pipeline.exceptions import PipelineStepFailed

from ingestion.loader import load_batch
from ingestion.sources import FILES
from orchestration.diagnostics import BlockedError, check_items, diagnose
from orchestration.pipeline import Batch
from orchestration.publication import current
from simulator.fixtures import write_fixture
from simulator.replay import replay

A = date(2018, 1, 1)
B = date(2018, 1, 2)


def test_controls_and_failures(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RUNTIME__DLTHUB_TELEMETRY", "false")
    source = tmp_path / "source"
    write_fixture(source, A, 2)
    root = tmp_path / "daily"
    for scenario, check, count in [
        ("clean", "", 0),
        ("drift", "header", None),
        ("duplicates", "raw.unique_item", 1),
        ("nulls", "bronze.seller_id.not_null", 8),
    ]:
        workspace = tmp_path / scenario
        replay(source, workspace, A, 2, 42, scenario)
        data = workspace / "data"
        (data / "ground_truth").rename(tmp_path / f"hidden-{scenario}")
        landing = data / "landing"
        if scenario == "clean":
            Batch(A, landing / str(A), root).run()
            assert not (root / "LAST_FAILURE").exists()
            continue
        before = current(root)
        assert before
        bad = landing / str(B)
        with pytest.raises(BlockedError, match=check):
            Batch(B, bad, root).run()
        assert current(root) == before
        with duckdb.connect(str(before / "warehouse.duckdb"), read_only=True) as db:
            assert db.execute("select count(*) from slv_order_items").fetchone() == (10,)
            assert db.execute("select gmv from fct_daily_state_kpis").fetchone() == (100,)
        folder = root / "incidents" / (root / "LAST_FAILURE").read_text()
        evidence = json.loads((folder / "evidence.json").read_text())
        assert evidence["check"] == check
        assert evidence["affected_count"] == count
        assert evidence["lag_days"] == 1
        assert evidence["freshness"] == "warning"
        assert evidence["missing_batch"] == str(B)
        assert evidence["published_gmv_change_brl"] == "0.00"
        assert "2018-01-02-0" not in str(evidence)
        assert diagnose(evidence) == json.loads((folder / "diagnosis.json").read_text())
        assert (
            diagnose(evidence)["cause"]
            == {
                "drift": "schema_drift",
                "duplicates": "duplicate_items",
                "nulls": "missing_seller",
            }[scenario]
        )
        if scenario != "nulls":
            assert diagnose(evidence)["exposed_kpis"] == ["gmv", "average_order_value"]
        if scenario == "duplicates":
            assert evidence["potential_gmv_brl"] == "10.00"
        if scenario == "drift":
            item = FILES["order_items"]
            probe = tmp_path / "probe"
            load_batch(probe, str(A), {"order_items": landing / str(A) / item})
            with pytest.raises(PipelineStepFailed, match="contract_mode=freeze"):
                load_batch(probe, str(B), {"order_items": bad / item})


def test_unavailable_and_unknown(tmp_path: Path) -> None:
    root = tmp_path / "daily"
    with pytest.raises(FileNotFoundError):
        Batch(A, tmp_path / "missing", root).run()
    assert current(root) is None
    assert diagnose({"check": "unmapped"})["cause"] == "unknown"
    report = next((root / "incidents").glob("*/diagnosis.json"))
    assert json.loads(report.read_text())["cause"] == "unknown"
    assert str(tmp_path) not in report.read_text()
    evidence = json.loads(report.with_name("evidence.json").read_text())
    assert evidence["freshness"] == "unavailable"
    assert evidence["published_gmv_change_brl"] is None


@pytest.mark.parametrize(
    ("status", "second_price", "expected"),
    [("canceled", 10, "0.00"), ("unavailable", 10, "0.00"), ("delivered", 11, None)],
)
def test_exposure_excludes_ineligible_and_ambiguous_items(
    tmp_path: Path, status: str, second_price: int, expected: str | None
) -> None:
    with duckdb.connect(str(tmp_path / "warehouse.duckdb")) as db:
        db.execute("create schema raw_olist")
        db.execute(
            "create table raw_olist.orders as select 'A' _batch_id, 1 order_id, ? order_status",
            [status],
        )
        db.execute(
            """create table raw_olist.order_items as
            select * from (values ('A', 1, 1, 10), ('A', 1, 1, ?), ('B', 1, 1, 10))
            as t(_batch_id, order_id, order_item_id, price)""",
            [second_price],
        )
    check_items(tmp_path, "B")
    with pytest.raises(BlockedError) as failure:
        check_items(tmp_path, "A")
    assert failure.value.count == 1
    assert failure.value.gmv == expected
