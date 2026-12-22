"""Generate isolated daily CSV deliveries without touching a warehouse."""

import argparse
import csv
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from simulator.fixtures import write_fixture
from simulator.replay import SCENARIOS, replay


def main() -> None:
    """Use an offline fixture by default or a validated Olist snapshot directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--start", type=date.fromisoformat, default=date(2018, 1, 1))
    parser.add_argument("--days", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scenario", choices=SCENARIOS, default="clean")
    parser.add_argument("--incident-day", type=date.fromisoformat)
    args = parser.parse_args()
    try:
        with TemporaryDirectory() as tmp:
            source = args.source
            if source is None:
                source = Path(tmp) / "fixture"
                write_fixture(source, args.start, args.days)
            replay(
                source,
                args.workspace,
                args.start,
                args.days,
                args.seed,
                args.scenario,
                args.incident_day,
            )
    except (ValueError, OSError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))
    print(f"Created {args.days} daily deliveries in {args.workspace / 'data' / 'landing'}")


if __name__ == "__main__":
    main()
