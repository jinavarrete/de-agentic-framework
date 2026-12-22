# Daily replay · v0.2 phase 1

Generate inputs only. This command never loads DuckDB, diagnoses an incident or
publishes a result. Run from the repository root after setup.

```sh
make inject-incident SCENARIO=clean
make inject-incident SCENARIO=drift
make inject-incident SCENARIO=nulls
make inject-incident SCENARIO=duplicates
```

Without Make, the equivalent duplicate example is

```sh
uv run python -m simulator --workspace data/simulations/duplicates --scenario duplicates
```

Choose a new WORKSPACE for every replay. Existing folders are refused. Each run has
its own data directory under the workspace, separate from the v0.1 daily pipeline.

- `data/landing/YYYY-MM-DD/` holds nine CSVs. Pass only the daily input folder to consumers.
- `data/ground_truth/run/chaos_manifest.json` contains the scenario, source hashes and expected evidence.
- `data/ground_truth/run/YYYY-MM-DD/` holds the pristine batch only for the affected day.
  Keep the entire ground_truth tree evaluator-only. Directory separation alone is
  not access control. Never publish it or pass it to the investigator.

The offline default uses three days starting 2018-01-01 and seed 42. Each has ten
orders at BRL 10 each. A fault affects the second day by default (the first for a
single-day window). Override with INCIDENT_DAY or --incident-day. Drift renames price,
nulls blanks eight seller IDs and duplicates repeats one eligible item. Prices exclude freight.

For a local snapshot obtained with `make data`, use a short window. Reference files
including geolocation are copied in full for each day and each clean twin.

```sh
make inject-incident SOURCE=data/raw START=2018-01-01 DAYS=3 SEED=42 SCENARIO=duplicates WORKSPACE=data/simulations/olist-example
```

Use untouched Olist files with unique order and order-specific customer IDs. Every
selected day needs records in all nine files. Days follow the source purchase date,
including later payments and reviews attached to the original order. They do not
represent the date each event became available. See the [acceptance evidence](../specs/2026-12-20_v0.2-reliability/acceptance.md).
