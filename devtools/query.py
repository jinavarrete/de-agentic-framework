"""Inspect a local warehouse without installing the DuckDB shell."""

import argparse
from pathlib import Path

import duckdb

from orchestration.publication import current

CATALOG = """
select table_schema, table_name, table_type
from information_schema.tables
where table_schema = 'main'
   or (table_schema = 'raw_olist' and not starts_with(table_name, '_dlt'))
order by table_schema, table_name
"""


def main() -> None:
    """List business relations by default or run a local read-only SQL query."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sql", nargs="?", default=CATALOG)
    parser.add_argument("--root", type=Path, default=Path())
    parser.add_argument(
        "--workspace", choices=["snapshot", "demo", "full", "daily"], default="snapshot"
    )
    args = parser.parse_args()
    root = args.root / "data"
    if args.workspace != "snapshot":
        root /= args.workspace
    if args.workspace == "daily":
        published = current(root)
        if published is None:
            parser.error("No verified daily publication available. Replay clean batches first.")
        root = published
    path = root / "warehouse.duckdb"
    if not path.is_file():
        parser.error(f"No warehouse at {path}. Build the selected workspace first.")
    with duckdb.connect(
        str(path), read_only=True, config={"enable_external_access": "false"}
    ) as db:
        result = db.execute(args.sql)
        print(" | ".join(column[0] for column in result.description))
        records = result.fetchmany(51)
        for row in records[:50]:
            print(" | ".join(str(value) for value in row))
        if len(records) > 50:
            print("Showing the first 50 rows.")


if __name__ == "__main__":
    main()
