import csv
import subprocess
import sys
from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pytest
from dlt.common.schema.exceptions import DataValidationError
from dlt.pipeline.exceptions import PipelineStepFailed

from ingestion.loader import load_batch
from ingestion.sources import FILES, HEADERS
from orchestration.fixtures import write_day


@pytest.fixture(autouse=True)
def isolate_dlt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("RUNTIME__DLTHUB_TELEMETRY", "false")


def fixture_files(root: Path) -> dict[str, Path]:
    def value(col: str) -> str:
        if col == "geolocation_lat":
            return "-0.00012345678901234567"
        if col.endswith(("_date", "_timestamp")):
            return "2026-01-01 00:15:00"
        return "1"

    files = {}
    for table, name in FILES.items():
        path = root / name
        with path.open("w", newline="", encoding="utf8") as stream:
            writer = csv.writer(stream)
            writer.writerow(HEADERS[table])
            writer.writerow([value(col) for col in HEADERS[table]])
        files[table] = path
    return files


@pytest.fixture
def workspace() -> Iterator[Path]:
    # dbt-duckdb parses paths as URLs. A '#' in a Windows temp path truncates the name.
    with TemporaryDirectory(dir=Path.cwd()) as folder:
        yield Path(folder)


def test_snapshot(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    tmp_path = workspace
    files = fixture_files(tmp_path)
    dbt = Path(sys.executable).with_name("dbt.exe" if sys.platform == "win32" else "dbt")
    monkeypatch.setenv("OLIST_DB", str(tmp_path / "warehouse.duckdb"))
    monkeypatch.setenv("DBT_SEND_ANONYMOUS_USAGE_STATS", "false")
    load_batch(tmp_path, "A", files)
    load_batch(tmp_path, "B", files)
    for retry in (False, True):
        if retry:
            load_batch(tmp_path, "A", files)
        subprocess.run(
            [
                str(dbt),
                "build",
                "--project-dir",
                "dbt_project",
                "--profiles-dir",
                "dbt_project",
                "--target-path",
                str(tmp_path / "target"),
            ],
            check=True,
        )
        with duckdb.connect(str(tmp_path / "warehouse.duckdb"), read_only=True) as db:
            assert db.execute(
                "select distinct geolocation_lat from brz_olist__geolocation"
            ).fetchall() == [(Decimal("-0.00012345678901234567"),)]
            # Early-morning orders must stay on the source date on non-UTC hosts.
            assert db.execute(
                "select cast(purchase_day as varchar), order_count from fct_daily_state_kpis"
            ).fetchall() == [("2026-01-01", 1)]
            for name in FILES:
                for table in (f"raw_olist.{name}", f"brz_olist__{name}"):
                    assert db.table(table).project("_batch_id").order("_batch_id").fetchall() == [
                        ("A",),
                        ("B",),
                    ]


@pytest.mark.parametrize("bad", ["renamed\n10", "price\noops"])
def test_contract(tmp_path: Path, bad: str) -> None:
    path = tmp_path / "items.csv"
    files = {"items": path}
    path.write_text("price\n10\n", encoding="utf8")
    load_batch(tmp_path, "A", files)
    load_batch(tmp_path, "B", {"new_table": path})
    path.write_text(bad, encoding="utf8")
    with pytest.raises(PipelineStepFailed, match="contract_mode=freeze") as failure:
        load_batch(tmp_path, "C", files)
    cause: BaseException = failure.value
    while cause.__cause__ is not None:
        cause = cause.__cause__
    assert isinstance(cause, DataValidationError)
    with duckdb.connect(str(tmp_path / "warehouse.duckdb"), read_only=True) as db:
        assert db.execute("select _batch_id from raw_olist.items").fetchall() == [("A",)]
        assert db.execute("select _batch_id from raw_olist.new_table").fetchall() == [("B",)]


def test_empty_review_text_on_first_day(tmp_path: Path) -> None:
    write_day(tmp_path, date(2018, 1, 1))
    path = tmp_path / "olist_order_reviews_dataset.csv"
    original = path.read_text(encoding="utf8")
    path.write_text(
        original.replace(",OK,Example,", ",,,").replace(",Great,Example,", ",,,"), encoding="utf8"
    )
    load_batch(tmp_path, "A", {"order_reviews": path})
    path.write_text(original, encoding="utf8")
    load_batch(tmp_path, "B", {"order_reviews": path})
    with duckdb.connect(str(tmp_path / "warehouse.duckdb"), read_only=True) as db:
        assert db.execute("""
            select _batch_id, count(*),count(review_comment_title), count(review_comment_message)
            from raw_olist.order_reviews group by 1 order by 1
        """).fetchall() == [("A", 2, 0, 0), ("B", 2, 2, 2)]
