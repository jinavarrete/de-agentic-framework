"""Shared operations for the CLI and Dagster. Paths are relative to the checkout."""

import csv
import os
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import duckdb
from filelock import FileLock

from devtools.reconcile import verify
from ingestion.loader import load_batch
from ingestion.sources import FILES, HEADERS
from orchestration.diagnostics import BlockedError, check_items, failed_test, record
from orchestration.publication import current, prepare, promote
from orchestration.recovery import check_source, hashes, previous_input, receipt, validate_day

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
    window_end: date | None = None
    correction: bool = False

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
                header = next(reader, [])
                if header != HEADERS[name]:
                    missing = sorted(set(HEADERS[name]) - set(header))
                    raise BlockedError("header", name, missing=missing)
                if not next(reader, []):
                    raise ValueError(f"Missing or invalid records in {path.name}")
        load_batch(self.target, self.key, paths)
        if not self.snapshot:
            directory = self.target / "batches"
            directory.mkdir(exist_ok=True)
            (directory / f"{self.key}.path").write_text(str(self.source.resolve()), encoding="utf8")

    def metrics(self) -> list[str]:
        """Return verified metrics for display after publication."""
        verify(self.target, self.inputs())
        with duckdb.connect(str(self.target / "warehouse.duckdb"), read_only=True) as db:
            sql = (PROJECT / "analyses/metrics.sql").read_text(encoding="utf8")
            result = db.execute(
                sql.replace("{{ ref('fct_daily_state_kpis') }}", "main.fct_daily_state_kpis")
            )
            values = result.fetchone()
            if values is None:
                raise ValueError("Missing KPI totals")
            return [
                column[0] + " " + ("undefined" if value is None else f"{value:.2f}")
                for column, value in zip(result.description, values, strict=True)
            ]

    def check(self) -> None:
        """Display reconciled totals for an isolated workspace."""
        print(*self.metrics(), sep="\n")

    def run(self) -> None:
        """Process the same batch without an orchestrator."""
        with execution(self.target) as job:
            job.load(self)
            job.finish()


class Execution:
    """Share one candidate between the raw and warehouse steps under one lock."""

    def __init__(self, root: Path):
        self.root = root
        self.base: Path | None = None
        self.batch: Batch | None = None
        self.request: Batch
        self.published = False
        self.unchanged = False
        self.attempts = 1
        self.frozen: Path | None = None
        self.started: float

    def load(self, request: Batch) -> None:
        """Freeze a delivery before attempting any database writes."""
        self.started = time.monotonic()
        self.request = request
        if not request.snapshot:
            check_source(request.source)
        self._attempt(build=False)

    def finish(self) -> None:
        """On a transient build failure retry the entire batch from its frozen copy."""
        if self.batch is None:
            raise RuntimeError("Daily publication requires a complete run")
        self._attempt(build=True)

    def _attempt(self, *, build: bool) -> None:
        reload_batch = not build
        while True:
            try:
                if reload_batch:
                    self._load(self.request)
                if build:
                    self._finish()
                return
            except Exception as exc:
                if self.request.snapshot or self.published:
                    raise
                transient = isinstance(
                    exc,
                    (TimeoutError, ConnectionError, InterruptedError, subprocess.TimeoutExpired),
                )
                if transient and self.attempts < 3:
                    time.sleep(self.attempts)
                    self.attempts += 1
                    reload_batch = True
                    continue
                record(
                    self.root,
                    self.base,
                    self.request.day,
                    exc,
                    self.request.window_end,
                    source=self.frozen or self.request.source,
                    attempts=self.attempts,
                    transient=transient,
                )
                raise

    def _load(self, request: Batch) -> None:
        if request.snapshot:
            self.batch = request
        else:
            self.base = current(self.root)
            source = self.frozen or request.source
            if request.correction:
                previous = previous_input(self.base, request.day)
                if self.base and previous and hashes(previous) == hashes(source):
                    self.batch = Batch(request.day, previous, self.base)
                    self.unchanged = True
                    return
            candidate = prepare(self.root, self.base, source)
            self.frozen = candidate / "input"
            self.batch = Batch(request.day, self.frozen, candidate)
            if request.correction:
                validate_day(self.frozen, request.day, previous)
        self.batch.ingest()
        if not request.snapshot:
            check_items(self.batch.target, self.batch.key)

    def _finish(self) -> None:
        if self.batch is None:
            raise RuntimeError("Missing batch")
        batch = self.batch
        if not self.unchanged:
            try:
                dbt("build", batch.target)
            except subprocess.CalledProcessError as exc:
                failure = failed_test(batch.target)
                if failure:
                    raise failure from exc
                raise
        values = batch.metrics()
        if not batch.snapshot:
            if not self.unchanged:
                promote(self.root, self.base, batch.target)
            self.published = True
            receipt(
                self.root,
                batch.target,
                batch.day,
                self.started,
                self.attempts,
                self.unchanged,
                self.request.window_end,
            )
        print(*values, sep="\n")


@contextmanager
def execution(root: Path) -> Iterator[Execution]:
    """Own the lock for a complete CLI or in-process Dagster execution."""
    with writer(root):
        yield Execution(root)
