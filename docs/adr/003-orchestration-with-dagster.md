# ADR-003: Orchestration with Dagster software-defined assets

- **Status:** Accepted
- **Date:** 2026-12-04
- **Deciders:** maintainer
- **Supersedes:** decision 6 of [ADR-001](001-architecture-and-execution-targets.md) ("No workflow
  orchestrator")

## Context

ADR-001 deferred orchestration: the daily cycle (simulate, build, check) was going to be a loop
driven by `make` and a Python runner, with an orchestrator only "if a real need appears". The
re-scoped v0.1 (spec [2026-12-01_v0.1-foundation](../../specs/2026-12-01_v0.1-foundation/spec.md))
creates that need:

- **More than one engine in the daily cycle.** A dlt load ([ADR-004](004-ingestion-with-dlt.md))
  now runs before `dbt build`, and the Quality agent runs after it. A hand-written runner would
  have to track dependencies, partial failures and reruns across the three.
- **The agents need asset-level context.** "Which assets did this batch touch, which failed,
  which are downstream of the failure" is the input of the Quality agent. An asset graph gives
  it directly; a script gives a log.
- **Event-driven work arrives later.** A sensor for "a new source appeared" (Builder agent, v0.4)
  and a weekly schedule (Insights agent, v0.2) are core scenarios, not extras.
- **The five-minute demo still holds.** Whatever orchestrates must run in process, from a fresh
  clone, without a long-running daemon or web server.

Facts verified on 2026-12-04 against PyPI:

- `dagster` 1.13.31 and `dagster-dbt` 0.29.31 (both released 2026-11-19), Apache-2.0, Python
  `>=3.11`. `dagster-dbt` supports `dbt-core>=1.7,<1.13`.
- `dbt-core` GA is **1.12** (1.12.7 on 2026-11-12, 1.12.8 on 2026-12-02). ADR-001's statement
  that 1.11 was the current GA line was already outdated when written; its decision ("pin the
  latest dbt-core 1.x") is unchanged and now resolves to 1.12. dbt-core 2.0 is at release
  candidate (2.0.0rc15, 2026-12-03), not GA.
- `apache-airflow` 3.4.0 (2026-11-06), Apache-2.0.
- Resolving `dlt[duckdb]`, `dbt-duckdb`, `dagster` and `dagster-dbt` together for Python 3.12
  gives 116 packages with no conflicts (`uv pip compile`, 2026-12-04).

## Decision

We will orchestrate the platform with **Dagster**, modeling the daily cycle as software-defined
assets in a new top-level package `orchestration/`:

- dlt resources and dbt models are Dagster assets (`dagster-dbt` reads the dbt manifest; the dlt
  integration or a thin asset wraps each dlt pipeline). The simulator's daily batch is the
  partition key.
- A daily schedule drives the cycle; sensors are added by the releases that need them.
- **`make demo` and CI materialize assets in process** (`dagster asset materialize` or
  `materialize()` in Python). The web server is a developer convenience (`dagster-webserver`
  in the dev dependency group, added when the first assets land), never a requirement to run
  the project.
- DuckDB allows one writer per file, so the cycle runs with a concurrency limit of one run.
- `dbt parse` runs in `make setup` and CI so the manifest exists when Dagster loads definitions.

## Consequences

- Easier: one graph shows ingestion, transformation and checks together; reruns of one
  partition are a first-class operation; agents get lineage and run status from an API instead
  of parsing logs.
- Harder: 116 runtime packages instead of zero, a framework to keep current (Dagster releases
  weekly), and one more concept for a reader of the repo.
- To watch: `dagster-dbt`'s `dbt-core<1.13` bound when dbt-core 1.13 or 2.0 reaches GA; Dagster's
  move towards the `dg` CLI and project layout; DuckDB write locks if a second run overlaps.

## Alternatives considered

### Airflow 3
Mature and the most widely deployed, with asset-aware scheduling since Airflow 3. It loses here
because running a cycle means running Airflow's services (scheduler, API server and a metadata
database; `airflow standalone` bundles them for development only), where Dagster materializes
assets inside one Python process, which is what the five-minute demo and CI need. Its dbt
integration also comes from a third-party package that maps dbt models to tasks, while the
agents want an asset graph they can query.

### `make` and a Python runner (ADR-001's original decision)
Zero dependencies and fully transparent. It loses once three engines and an agent share the
cycle: we would rebuild dependency tracking, partitioned reruns, schedules and run history by
hand, and the agents would read logs instead of asset metadata.
