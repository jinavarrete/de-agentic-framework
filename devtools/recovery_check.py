"""Build independent references and compare every Silver and Gold business row."""

import argparse
import json
import os
import shutil
from datetime import date, timedelta
from pathlib import Path

import duckdb

from orchestration.__main__ import run
from orchestration.diagnostics import BlockedError
from orchestration.pipeline import Batch, dbt
from orchestration.publication import current
from orchestration.recovery import hashes
from simulator.fixtures import write_fixture
from simulator.replay import replay


def rebuild(landing: Path, destination: Path, days: list[date]) -> Path:
    """Start empty and build once after loading all clean input days."""
    destination.mkdir(parents=True, exist_ok=False)
    for day in days:
        batch = Batch(day, landing / str(day), destination)
        batch.ingest()
    dbt("build", destination)
    batch.check()
    return destination


def compare(root: Path, reference: Path) -> int:
    """Check multiset equality in both directions, including repeated rows."""
    actual = current(root)
    if actual is None:
        raise ValueError("No publication to compare")
    with duckdb.connect() as db:
        for alias, folder in (("observed", actual), ("expected", reference)):
            path = str((folder / "warehouse.duckdb").resolve()).replace("'", "''")
            db.execute(f"attach '{path}' as {alias} (read_only)")
        tables = db.execute("""
            select table_name from information_schema.tables
            where table_catalog = 'expected' and table_schema = 'main'
              and regexp_matches(table_name, '^(slv_|dim_|fct_)')
        """).fetchall()
        if len(tables) != 19:
            raise ValueError("Expected nine Silver and ten Gold tables")
        for (name,) in tables:
            left = f"observed.main.{name}"
            right = f"expected.main.{name}"
            if db.execute(
                """
                (select * from query_table(?) except all select * from query_table(?))
                union all
                (select * from query_table(?) except all select * from query_table(?)) limit 1
            """,
                [left, right, right, left],
            ).fetchone():
                raise ValueError(f"Business row mismatch in {name}")
    return len(tables)


def seed(root: Path, verified: Path) -> None:
    """Fork a verified generation for independent local experiments."""
    shutil.copytree(verified, root / "generations" / verified.name)
    (root / "CURRENT").write_text(verified.name, encoding="ascii")


def exercise(
    workspace: Path, scenario: str, start: date, source: Path | None, engine: str
) -> dict[str, object]:
    """Inject a single fault, verify the block, repair twice and compare the rebuild."""
    workspace.mkdir(parents=True, exist_ok=False)
    if source is None:
        source = workspace / "source"
        write_fixture(source, start, 2)
    bad = workspace / "fault"
    clean = workspace / "control"
    replay(source, bad, start, 2, 42, scenario)
    replay(source, clean, start, 2, 42, "clean")
    landing = bad / "data/landing"
    supplied = clean / "data/landing"
    root = bad / "data/daily"
    day = start + timedelta(days=1)
    run(Batch(start, landing / str(start), root), engine)
    baseline = current(root)
    if baseline is None:
        raise ValueError("Missing clean baseline")
    try:
        Batch(day, landing / str(day), root).run()
    except BlockedError as exc:
        check = exc.check
    else:
        raise ValueError("Incident escaped detection")
    incident = root / "incidents" / (root / "LAST_FAILURE").read_text(encoding="ascii")
    quarantine = incident / "quarantine"
    checksum = json.loads((quarantine / "manifest.json").read_text(encoding="utf8"))["sha256"]
    if (
        current(root) != baseline
        or hashes(quarantine) != checksum
        or checksum != hashes(landing / str(day))
    ):
        raise ValueError("Invalid isolation or quarantine")
    correction = Batch(day, supplied / str(day), root, correction=True)
    run(correction, engine)
    recovered = current(root)
    receipt_path = (
        root / "receipts" / ((root / "LAST_RECEIPT").read_text(encoding="ascii") + ".json")
    )
    result = json.loads(receipt_path.read_text(encoding="utf8"))
    if result["status"] != "RECOVERED" or result["lag_days"] != 0:
        raise ValueError("Incomplete recovery")
    reference = rebuild(supplied, workspace / "reference", [start, day])
    compare(root, reference)
    run(correction, engine)
    if current(root) != recovered:
        raise ValueError("Repeated correction changed the publication")
    return {
        "check": check,
        "recovery_seconds": result["elapsed_seconds"],
        "incident_to_publication_seconds": result["incident_to_publication_seconds"],
        "lag_days": result["lag_days"],
        "tables_matched": compare(root, reference),
    }


def main() -> None:
    """Run one self-contained recovery demonstration, offline unless --source is set."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument(
        "--scenario", choices=["drift", "nulls", "duplicates"], default="duplicates"
    )
    parser.add_argument("--source", type=Path)
    parser.add_argument("--engine", choices=["cli", "dagster"], default="cli")
    parser.add_argument("--start", type=date.fromisoformat, default=date(2018, 1, 1))
    args = parser.parse_args()
    os.environ["RUNTIME__DLTHUB_TELEMETRY"] = "false"
    os.environ["DAGSTER_DISABLE_TELEMETRY"] = "1"
    report = exercise(args.workspace, args.scenario, args.start, args.source, args.engine)
    output = json.dumps(report, indent=2)
    (args.workspace / "summary.json").write_text(output + "\n", encoding="utf8")
    print(output)


if __name__ == "__main__":
    main()
