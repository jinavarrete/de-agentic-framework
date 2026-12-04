# ADR-001: Medallion lakehouse on dbt with two execution targets

- **Status:** Accepted. Decision 3 superseded by [ADR-004](004-ingestion-with-dlt.md); decision 6
  superseded by [ADR-003](003-orchestration-with-dagster.md) (2026-12-04)
- **Date:** 2026-12-02
- **Deciders:** maintainer

## Context

The platform has to behave like production (data arrives daily, breaks, drifts) and, at the same
time, be cloneable and runnable by a reviewer in under five minutes, with free CI. It also has to
show a real cloud deployment, because that is where these patterns live in practice.

The data is small: the Olist dataset has about 100k orders and roughly 1.5M rows across its nine
tables (most of them in geolocation). Anything that needs a cluster to process it locally is
overhead, not realism.

Facts verified on 2026-12-01:

- **dbt-core 1.11** is the current GA line (1.11.1 was yanked from PyPI). dbt-core v2 is in alpha
  under Apache-2.0; the Fusion distribution is proprietary and its DuckDB support is in beta.
- **dbt-duckdb** runs the full dbt workflow locally against an embedded DuckDB file.
- **MetricFlow** is Apache-2.0 from version 0.209 and renders DuckDB SQL through the dbt adapter;
  only dbt's hosted semantic layer service remains proprietary.
- **Databricks Free Edition** offers serverless compute, one 2X-Small SQL warehouse, Unity Catalog
  and Genie, for non-commercial use only.

## Decision

1. **Medallion layers in one dbt project** (`dbt_project/`): landing files → Bronze (raw rows plus
   audit columns, idempotent per daily batch) → Silver (typed, deduplicated, contracts) → Gold (star
   schema: `fct_orders`, `fct_order_items`, `fct_payments`, `fct_reviews`, `dim_customer`,
   `dim_seller`, `dim_product`, `dim_date`, `dim_geography`).
2. **Two execution targets for the same project.** `local` runs on DuckDB and is the primary target
   until v0.5, and the only one in CI. `databricks` runs on Databricks Free Edition with Delta and
   Unity Catalog from v0.5. Engine differences live only in macros resolved with
   `adapter.dispatch`; model files never branch on the target.
3. **Bronze reads landing files directly** through a dispatched macro (`read_csv` on DuckDB,
   `read_files` on Databricks). There is no separate loader, so lineage starts at the file. The
   Python `ingestion/` package only selects the target and runs dbt.
4. **Pin the latest dbt-core 1.x** with dbt-duckdb. Moving to dbt-core v2 is a new ADR, once it is
   GA. Fusion is out while it is proprietary.
5. **MetricFlow** is the semantic layer, run locally from the open-source package, when metrics
   land in v0.2.
6. **No workflow orchestrator.** The daily cycle (simulate, build, check) is a loop driven by
   `make` and a Python runner. An orchestrator comes with an ADR if a real need appears.

## Consequences

- Easier: a fresh clone runs end to end on a laptop and in free CI; the same models, tests and
  contracts are the deployment unit on both targets.
- Harder: Delta-only features (time travel, change data feed) stay out of the core path; dialect
  differences must be caught before v0.5. A CI job compiling against the `databricks` target is
  part of that release.
- To watch: dbt-core v2 reaching GA; changes to Free Edition limits or terms.

## Alternatives considered

### Spark (PySpark + Delta) locally
A JVM and Spark session in every test run makes CI slow and the five-minute goal unrealistic, for
a dataset that fits in memory many times over.

### Databricks as the only target
Nobody can run the project without an account and credentials, and CI would need secrets for every
check. It also hides the portability of the dbt project, which is part of the point.

### A Python loader into raw tables (custom, or a load library such as dlt)
One more moving part and, for dlt, one more dependency, for files dbt can read directly. It stays
an option for the "new source appears" scenario if the source is an API rather than files.

### SQLMesh instead of dbt
Technically strong, but dbt is what the target audience runs and what language models write best,
which matters when agents generate the models.
