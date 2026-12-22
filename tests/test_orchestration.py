"""Verify daily parity, bounded replacement and failure behavior."""

import sys
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

import dagster as dg
import duckdb
import pytest
from filelock import Timeout

from devtools.query import main as query
from orchestration.__main__ import main
from orchestration.definitions import days, defs, materialize
from orchestration.fixtures import write_day
from orchestration.pipeline import Batch, dbt, writer
from orchestration.publication import current


@pytest.fixture
def root(monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    with TemporaryDirectory(dir=Path.cwd()) as folder, monkeypatch.context() as env:
        env.chdir(folder)
        env.setenv("USERPROFILE", folder)
        env.setenv("HOME", folder)
        env.setenv("RUNTIME__DLTHUB_TELEMETRY", "false")
        yield Path(folder)


def test_definitions(root: Path) -> None:
    dg.Definitions.validate_loadable(defs)
    assert defs.resolve_schedule_def("daily_olist_schedule").cron_schedule == "0 6 * * *"
    assert days.has_partition_key("2026-01-01")
    with writer(root), pytest.raises(Timeout), writer(root):
        pytest.fail("Concurrent writer accepted")


def test_no_credentials(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("KAGGLE_API_TOKEN", "KAGGLE_KEY", "KAGGLE_USERNAME"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(sys, "argv", ["orchestration", "full"])
    with pytest.raises(ValueError, match="KAGGLE_API_TOKEN"):
        main()


def test_read_only(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    Path("data").mkdir()
    with duckdb.connect("data/warehouse.duckdb") as db:
        db.execute("create table orders as select 1 as id")
    monkeypatch.setattr(sys, "argv", ["query"])
    query()
    assert "main | orders" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["query", "delete from orders"])
    with pytest.raises(duckdb.Error, match="read-only"):
        query()


def business_rows(target: Path) -> list[tuple[object, ...]]:
    with duckdb.connect(str(target / "warehouse.duckdb"), read_only=True) as db:
        return db.execute(
            "select * from fct_daily_state_kpis order by purchase_day,customer_state"
        ).fetchall()


def test_daily(root: Path) -> None:
    first, second = date(2026, 1, 1), date(2026, 1, 2)
    landing = root / "landing"

    def batch(day: date, target: str) -> Batch:
        return Batch(day, landing / str(day), root / target)

    for day in (first, second):
        write_day(landing / str(day), day)
        batch(day, "cli").run()
        materialize(batch(day, "dagster"))
    cli = current(root / "cli")
    dagster = current(root / "dagster")
    assert cli
    assert dagster
    original = business_rows(cli)
    assert len(original) == 2
    assert original == business_rows(dagster)
    write_day(landing / str(first), first, price=17)
    materialize(batch(first, "dagster"))
    updated = current(root / "dagster")
    assert updated
    revised = business_rows(updated)
    assert business_rows(dagster) == original
    assert revised[0][2] == 37
    assert revised[1] == original[1]
    # A fresh target receives both corrected partitions before a single full rebuild.
    batch(first, "clean").ingest()
    batch(second, "clean").ingest()
    dbt("build", root / "clean")
    batch(second, "clean").check()
    assert revised == business_rows(root / "clean")
    with duckdb.connect(str(root / "clean/warehouse.duckdb")) as db:
        db.execute("update fct_daily_state_kpis set gmv=0")
    with pytest.raises(ValueError, match="gmv mismatch"):
        batch(second, "clean").check()
