# Local daily runs and backfills

Run from the checkout root after `make setup`. The daily job expects all nine nonempty
CSV files in each `data/landing/YYYY-MM-DD/` directory with [these headers](../ingestion/sources.py).
Keep historical directories available for independent reconciliation. Each day contributes
its own orders and child records. Shared reference rows may repeat unchanged. This is a
batch replacement interface, not change data capture or historical event simulation.

## Five-minute walkthrough

1. Run `make demo`. This creates invented records in `data/demo/raw` and a DuckDB file
   in `data/demo`. No credentials, hosted services or daemon are needed.
2. Run `uv run python -m devtools.query --workspace demo` and locate the Gold facts.
3. Compare `select * from fct_order_items` and `select * from fct_daily_state_kpis`.
   The canceled item costs 90 and is excluded from the final GMV of 30.
4. Run the same demo again. The single snapshot batch replaces itself.
5. For the real dataset run `make demo-full` separately. It reuses `data/raw`, downloading
   only when absent, and writes `data/full/warehouse.duckdb`. Use `--workspace full`
   to query it. The developer snapshot at `data/warehouse.duckdb` is untouched.

## Daily partitions

```bash
uv run python -m orchestration daily --start 2026-01-01 --end 2026-01-02
uv run python -m orchestration daily --start 2026-01-01 --engine cli
uv run python -m devtools.query --workspace daily "select * from fct_daily_state_kpis order by purchase_day"
```

The first command processes two dates inclusively through Dagster. The second replaces
only the first input batch through the shared Python implementation. Raw ingestion is
incremental. Bronze views reflect the replacement. Silver and Gold rebuild from all loaded
partitions, and the checker rereads each registered CSV folder. A failed check stops the
command before printing metrics. DuckDB tables may already have been written, so correct
the input and rerun before using a failed workspace. Automatic quarantine belongs to v0.2.

The daily workspace is `data/daily`. Its `batches` directory records source paths per date.
Keep landing data immutable except when correcting and replaying that same partition.
The job takes a process lock for the complete cycle. A competing writer fails immediately.

## Observe the graph

Run `make parse` after changes to dbt. Start `uv run dagster dev -m orchestration.definitions`
to inspect the nine source assets and 28 dbt models. The two asset groups execute in
sequence. Dagster registers individual model materializations in dependency order after
a successful build and reconciliation. The daily schedule is configured at 06:00 UTC
and requires an enabled schedule and daemon. Local tests use an in-process instance.

## Local verification on 2026-12-17

A local clone of the phase 2 commit with the phase 3 changes applied used Windows,
Python 3.12.12 and a warm uv package cache. Setup took 39.5 seconds. With Kaggle variables
unset and uv offline, two fixture runs took 48.9 and 28.0 seconds. The full run matched
all 10,689 source groups. The [integration test](../tests/test_orchestration.py) compares
two daily partitions using both engines, corrects the first day, checks the second stays
unchanged, compares the KPI rows with a clean rebuild, then corrupts GMV to exercise failure.
Hosted CI and the independent README review are still pending.
