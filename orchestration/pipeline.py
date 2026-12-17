"""Shared operations for the CLI and Dagster. Paths are relative to the checkout."""

import csv
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import duckdb
from filelock import FileLock

from devtools.reconcile import verify
from ingestion.loader import load_batch
from ingestion.sources import FILES, HEADERS

PROJECT = Path("dbt_project").resolve()


def dbt(command: str, root: Path | None = None) -> None:
    """Run the locked dbt executable, isolating each target's database and output."""
    binary = Path(sys.executable).with_name("dbt.exe" if sys.platform == "win32" else "dbt")
    env = dict(os.environ, DBT_SEND_ANONYMOUS_USAGE_STATS="false")
    if root:
        env.update(
            OLIST_DB=str(root.resolve() / "warehouse.duckdb"),
            DBT_TARGET_PATH=str(root.resolve() / "target"),
            DBT_LOG_PATH=str(root.resolve() / "logs"),
        )
    subprocess.run(  # noqa: S603 - fixed executable and project, no shell
        [
            str(binary),
            command,
            "--project-dir",
            str(PROJECT),
            "--profiles-dir",
            str(PROJECT),
            "--quiet",
        ],
        env=env,
        check=True,
    )


def writer(root: Path) -> FileLock:
    """Hold one process lock across ingestion, dbt and reconciliation."""
    root.mkdir(parents=True, exist_ok=True)
    return FileLock(root / ".writer.lock", timeout=0)


@dataclass(frozen=True)
class Batch:
    """One complete nine-file delivery, identified by business day or snapshot."""

    day: date
    source: Path
    target: Path
    snapshot: bool = False

    @property
    def key(self) -> str:
        """Return the stable replacement key."""
        return "snapshot" if self.snapshot else self.day.isoformat()

    def inputs(self) -> dict[str, Path]:
        """Recover the accepted partition list independently of warehouse contents."""
        if self.snapshot:
            return {self.key: self.source}
        folder = self.target / "batches"
        return {p.stem: Path(p.read_text(encoding="utf8")) for p in sorted(folder.glob("*.path"))}

    def ingest(self) -> None:
        """Validate the input boundary before dlt can mutate any table."""
        paths = {n: self.source / f for n, f in FILES.items()}
        for name, path in paths.items():
            with path.open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.reader(stream)
                if next(reader, []) != HEADERS[name] or not next(reader, []):
                    raise ValueError(f"Missing or invalid records in {path.name}")
        load_batch(self.target, self.key, paths)
        if not self.snapshot:
            directory = self.target / "batches"
            directory.mkdir(exist_ok=True)
            (directory / f"{self.key}.path").write_text(str(self.source.resolve()), encoding="utf8")

    def check(self) -> None:
        """Print only reconciled metrics."""
        verify(self.target, self.inputs())
        with duckdb.connect(str(self.target / "warehouse.duckdb"), read_only=True) as db:
            sql = (PROJECT / "analyses/metrics.sql").read_text(encoding="utf8")
            result = db.execute(
                sql.replace("{{ ref('fct_daily_state_kpis') }}", "main.fct_daily_state_kpis")
            )
            values = result.fetchone()
            if values is None:
                raise ValueError("Missing KPI totals")
            for column, value in zip(result.description, values, strict=True):
                print(column[0], "undefined" if value is None else f"{value:.2f}")

    def run(self) -> None:
        """Process the same batch without an orchestrator."""
        with writer(self.target):
            self.ingest()
            dbt("build", self.target)
            self.check()
