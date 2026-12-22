"""Run offline fixtures, the real snapshot or a bounded daily backfill."""

import argparse
import os
from datetime import date, timedelta
from pathlib import Path

from ingestion.download import download
from orchestration.diagnostics import investigate
from orchestration.fixtures import write_day
from orchestration.pipeline import Batch
from orchestration.publication import current


def run(batch: Batch, engine: str) -> None:
    """Select an execution engine without changing business logic."""
    if engine == "cli":
        batch.run()
    else:
        from orchestration.definitions import materialize

        materialize(batch)


def main() -> None:
    """Resolve input and target paths before materialization."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode", choices=["demo", "full", "daily", "investigate", "recover", "reconcile"]
    )
    parser.add_argument("--root", type=Path, default=Path())
    parser.add_argument("--engine", choices=["cli", "dagster"], default="dagster")
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat)
    parser.add_argument("--correction", type=Path)
    args = parser.parse_args()
    os.environ["DAGSTER_DISABLE_TELEMETRY"] = "1"
    os.environ["RUNTIME__DLTHUB_TELEMETRY"] = "false"
    os.environ["DBT_SEND_ANONYMOUS_USAGE_STATS"] = "false"
    data = args.root / "data"
    target = data / "daily"
    if args.mode == "recover":
        if not args.start or not args.correction or args.end:
            parser.error("recover requires --start YYYY-MM-DD and --correction DIR for one day")
        run(Batch(args.start, args.correction, target, correction=True), args.engine)
        return
    if args.correction:
        parser.error("--correction requires recover")
    if args.mode == "reconcile":
        published = current(target)
        if not published:
            parser.error("No verified daily publication")
        Batch(date.min, published / "input", published).check()
        return
    if args.mode == "investigate":
        try:
            investigate(data / "daily")
        except FileNotFoundError:
            parser.error("No failure recorded for this workspace")
        return
    if args.mode == "daily":
        if args.start is None or (args.end and args.end < args.start):
            parser.error("daily requires --start and an optional inclusive --end >= start")
        day = args.start
        while day <= (args.end or args.start):
            run(
                Batch(day, data / "landing" / str(day), data / "daily", window_end=args.end),
                args.engine,
            )
            day += timedelta(days=1)
        return
    if args.start or args.end:
        parser.error("date ranges apply only to daily loads")
    if args.mode == "demo":
        target = data / "demo"
        day = date(2026, 1, 1)
        write_day(target / "raw", day)
        run(Batch(day, target / "raw", target, True), args.engine)
    else:
        if not (data / "raw").exists():
            download(data)
        run(Batch(date.today(), data / "raw", data / "full", True), args.engine)


if __name__ == "__main__":
    main()
