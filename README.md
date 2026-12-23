# Agentic Data Platform

**Can an AI assistant explain a data incident better than a rules-based runbook?**

On 24 answerable Olist incidents tested three times each, the Python runbook
gave an evidenced diagnosis and a safe next step **72/72** times. Claude Haiku 5.5
did so **71/72** times. All three fault families were covered by the rules.
The paired difference was −1.39 percentage points (95% bootstrap interval −4.17 to 0.00).

The bigger gap was impact reporting. The runbook calculated it automatically.
Haiku returned state-level estimates in 27 of 72 attempts, all within tolerance.
We kept the runbook and recommend automating mandatory calculations.

[Experimental report](specs/2026-12-22_v0.3-investigator/results.md) | [Public results](specs/2026-12-22_v0.3-investigator/campaign-results.json) | [Compare releases](VERSIONS.md)

## Incident investigation in v0.3.0

<img src="docs/architecture/investigation-results-v0.3.0.drawio.png" width="540" alt="Diagnosis and impact coverage across 72 answerable attempts per method">

[Edit the results graphic](docs/architecture/investigation-results-v0.3.0.drawio)

The 40 held-out days include 24 answerable incidents, eight clean controls and
eight ambiguous cases. Both methods investigated identical evidence in isolation.
Three rounds produced 120 pairs. The evaluator kept the answers private.

![Paired benchmark](docs/architecture/paired-investigation-v0.3.0.drawio.png)

[Edit the benchmark diagram](docs/architecture/paired-investigation-v0.3.0.drawio) | [Protocol](specs/2026-12-22_v0.3-investigator/protocol.md)

The agent can inspect aggregates and ask for calculations. It cannot modify
the warehouse or publish a batch. The host records usage and validates responses.

![Execution controls](docs/architecture/investigator-runtime-v0.3.0.drawio.png)

[Edit the runtime diagram](docs/architecture/investigator-runtime-v0.3.0.drawio)

After `uv sync --locked`, run `make eval RUNS=3` for an offline rehearsal with
synthetic cases and scripted responses. It requires no API key and generates
a separate result. See [release snapshots](VERSIONS.md) for the live campaign revision.

## Daily recovery in v0.2.0

On January 2, 2018, the Olist sample contained 233 eligible item lines. Replaying 24
of them would have added **BRL 2,592.51** to GMV. The pipeline blocked the simulated
delivery before publication. Readers kept the previous verified data throughout recovery.

![Daily checks, quarantine, corrected replay and atomic DuckDB publication](docs/architecture/daily-recovery-v0.2.0.drawio.png)

[Edit in draw.io](docs/architecture/daily-recovery-v0.2.0.drawio) |
[Recovery walkthrough](docs/recovery.md) |
[Results and timings](specs/2026-12-20_v0.2-reliability/acceptance.md)

After [local setup](#try-it-locally), run the offline rehearsal in a fresh workspace.

```sh
make recovery-demo WORKSPACE=data/demo-recovery SCENARIO=duplicates
```

A missing column, a spike in nulls and duplicate items each triggered quarantine.
After correction, all 19 Silver and Gold tables matched a clean rebuild. Repeating
the correction preserved the published generation. A separate late item changed
only its original day's GMV by BRL 152. These are controlled experiments on real
source files. A human supplies the corrected partition.

## Snapshot baseline

**[v0.1.0 released](https://github.com/jinavarrete/de-agentic-framework/releases/tag/v0.1.0).** dlt loads nine Olist CSVs into DuckDB. dbt transforms
and tests the data. Its 28 models passed 60 data tests. Independent Python calculations matched all
10,689 day/state groups after correcting a date conversion that affected 3,639 groups.
[Read the investigation](docs/devlog/2026-12-17.md). Run the Dagster demo with invented
records or reproduce the full snapshot below. The [continuous integration (CI) workflow](.github/workflows/ci.yml)
checks the fixture pipeline on pushes and pull requests.

## Architecture in v0.1.0

![Dagster or the Python CLI coordinates the Olist load into DuckDB. Python independently calculates six components from the same CSVs and checks them against Gold.](docs/architecture/olist-technical-v0.1.0.drawio.png)

[Edit in draw.io](docs/architecture/olist-technical-v0.1.0.drawio) ·
[Model grains and joins](docs/warehouse-design.md) ·
[Full snapshot CI run](https://github.com/jinavarrete/de-agentic-framework/actions/runs/50139273598)

## Gold dimensional model

The five dimensions describe customers, geography, dates, products and sellers.
Four transaction facts preserve orders, items, payments and reviews at their own grains.
The fifth fact aggregates eligible orders by purchase day and state. Item prices and
review scores are grouped separately per order so multiple reviews cannot inflate GMV.

![Gold tables, composite keys and relationships tested by dbt](docs/architecture/olist-gold-v0.1.0.drawio.png)

[Editable model](docs/architecture/olist-gold-v0.1.0.drawio) ·
[Gold contracts](dbt_project/models/gold/schema.yml) ·
[KPI calculation](dbt_project/models/gold/fct_daily_state_kpis.sql)

### How a daily run works

| Diagram | What to look for | Editable source |
| --- | --- | --- |
| [Orchestration & execution](docs/architecture/orchestration-v0.1.0.drawio.png) | How Dagster and the CLI share a workspace lock and replay one partition. | [draw.io](docs/architecture/orchestration-v0.1.0.drawio) |
| [Data quality & reconciliation](docs/architecture/data-quality-v0.1.0.drawio.png) | How an independent CSV calculation caught a timezone error after 60 dbt tests passed. | [draw.io](docs/architecture/data-quality-v0.1.0.drawio) |

## Roadmap

| Milestone | Evidence a reviewer will be able to inspect | Status |
|---|---|---|
| Foundation | [CI](.github/workflows/ci.yml), [tests](tests/), [architecture decisions](docs/adr/) | Available |
| v0.1 · Local pipeline | SQL models, independent key performance indicator (KPI) checks and a credential-free demo | Released |
| [v0.2 · Reliability](specs/2026-12-20_v0.2-reliability/spec.md) | [Daily replay](simulator/README.md), [quarantine and recovery](docs/recovery.md) | Verified |
| v0.3 · Investigation | Rules vs. one read-only agent on held-out cases | [Released](specs/2026-12-22_v0.3-investigator/results.md) |
| v0.4 · Portability | DuckDB vs. Databricks results and Spark execution plans | Planned |
| v0.5 · Business value | Reviewed cost and impact report | Planned |
| v1.0 · Case study | Reproducible release, video and limitations | Planned |

[Roadmap and backlog](ROADMAP.md) · [v0.1 specification](specs/2026-12-01_v0.1-foundation/spec.md) · [Acceptance checks](specs/2026-12-01_v0.1-foundation/acceptance.md)

## Try it locally

Install Git and [uv](https://docs.astral.sh/uv/). Both paths start with a checkout.

```bash
git clone https://github.com/jinavarrete/de-agentic-framework.git
cd de-agentic-framework
```

With GNU Make and a POSIX shell, run these commands.

```bash
make setup
make demo
make check
```

In PowerShell without Make, use these commands from the same repository root.

```powershell
uv sync --locked
uv run python -m orchestration demo
uv run python -m devtools.query --workspace demo "select * from fct_daily_state_kpis"
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

The demo runs dlt, 28 dbt models and reconciliation in process through Dagster.
One delivered order has two items priced at BRL 10 and BRL 20. The canceled order is
excluded, so both GMV and average order value are BRL 30. The only delivered order
with both dates arrived on time (0% late). Two reviews average 4 out of 5.
On Windows with Python 3.12.12,
setup took 39.5 seconds with cached packages. The first and second fixture runs
took 48.9 and 28.0 seconds. No cloud credentials are needed.

## Reproduce the full snapshot

Read the [Olist attribution and credential setup](DATA_LICENSE.md) first. Run from the
repository root. The download refuses to overwrite an existing snapshot.

```bash
make data        # once per fresh workspace
make demo-full   # Dagster, uses data/raw and writes data/full/warehouse.duckdb
```

To run each step separately against the original snapshot workspace, use the following
commands after downloading the CSVs.

```bash
make snapshot    # dlt → raw_olist
make warehouse   # dbt build
make reconcile   # independent CSV counts and daily KPI checks
```

See the [model grains](docs/warehouse-design.md) and [metric query](dbt_project/analyses/metrics.sql).

## Explore the warehouse

For a guided SQL walkthrough, open [six read-only queries](docs/explore.sql) in a
DuckDB editor. The example reconstructs the leading day and state from individual items.

From the repository root, list relations, inspect columns, then follow a metric back
to its inputs. The query command opens DuckDB read-only and displays up to 50 rows.
Use `demo` after the quickstart, `full` after `make demo-full` or `daily` after a daily run.
Omit `--workspace` only for `data/warehouse.duckdb`, built by `make snapshot` and `make warehouse`.

```bash
uv run python -m devtools.query --workspace demo
uv run python -m devtools.query --workspace demo "describe main.fct_daily_state_kpis"
uv run python -m devtools.query --workspace demo "select customer_state, sum(gmv) as gmv from main.fct_daily_state_kpis group by 1 order by 2 desc"
```

Generate the demo catalog in a POSIX shell with
`OLIST_DB="$PWD/data/demo/warehouse.duckdb" make catalog`. In PowerShell, scope the
database override to the command so later snapshot builds keep their default path.

```powershell
& { $previous = $env:OLIST_DB
    try {
        $env:OLIST_DB = (Resolve-Path data/demo/warehouse.duckdb).Path
        uv run dbt docs generate --static --project-dir dbt_project --profiles-dir dbt_project
    } finally { $env:OLIST_DB = $previous }
}
```

Open `dbt_project/target/static_index.html` locally. Search for `fct_daily_state_kpis`
and expand the lineage graph. For a different catalog, set `OLIST_DB` to that workspace's
absolute database path before running `make catalog`. Close external database clients
before loading data. See [daily orchestration and backfills](docs/orchestration.md).

## Portability target for v0.4

The first four metrics are GMV, average order value, late-delivery rate and average review
score by purchase day and customer state. The design keeps additive components in Gold so
regional totals can be recomputed without averaging averages.

Checks decide whether a batch can advance. Both investigators receive the same sanitized
evidence. The experiment measures diagnosis, impact estimates, safe recommendations, time
and cost.

Portability is a claim to test. Compare CLI and Dagster outputs first, then run the same
dbt models on two engines and document every adapter-specific exception.

## Engineering decisions

- [Storage and transformations](docs/adr/001-architecture-and-execution-targets.md),
  [orchestration](docs/adr/003-orchestration-with-dagster.md) and
  [ingestion](docs/adr/004-ingestion-with-dlt.md).
- [Agent runtime](docs/adr/002-agent-runtime.md), [tracing](docs/adr/005-agent-traces-with-opentelemetry.md)
  and [business reporting](docs/adr/006-business-layer.md).
- [Development playbooks](.claude/skills/), [working agreements](CLAUDE.md) and
  [implementation plan](specs/2026-12-01_v0.1-foundation/plan.md).

## License

Code: [Apache-2.0](LICENSE). Data: the Olist dataset is published by Olist on Kaggle under
CC BY-NC-SA 4.0 (non-commercial, share-alike, attribution). It is downloaded at run time and never
redistributed in this repository.

This is a personal project, not affiliated with Olist or any company.
