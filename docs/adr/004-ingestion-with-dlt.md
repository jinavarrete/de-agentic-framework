# ADR-004: Ingestion with dlt and explicit schema contracts

- **Status:** Accepted
- **Date:** 2026-12-04
- **Deciders:** maintainer
- **Supersedes:** decision 3 of [ADR-001](001-architecture-and-execution-targets.md) ("Bronze
  reads landing files directly"), and the rejection of dlt in its *Alternatives considered*

## Context

ADR-001 let dbt read the simulator's landing CSV files directly, with no loader, because the
files are local and small. Two things changed with the re-scoped v0.1 and the roadmap:

- **Load metadata is the Quality agent's raw material.** Which batch was loaded when, with which
  schema, and whether the schema changed, are the first questions of a root-cause analysis. A
  loader that records them as data (load ids, schema versions, load packages) answers them
  without parsing file paths.
- **Not every future source is a file.** The "new source appears" scenario (Builder agent, v0.4)
  and the Databricks target (v0.5) need the same ingestion pattern for APIs and for files.
  Building it once, now, on the simple case, is cheaper than retrofitting it.

The cost is real: dlt evolves schemas by default. A renamed column becomes a new column and the
old one fills with nulls, so the *schema drift* chaos scenario would be absorbed silently instead
of failing. The decision has to state where drift is detected.

Facts verified on 2026-12-04:

- `dlt` 1.33.0 (2026-12-02), Apache-2.0, Python `>=3.10,<3.15`, with a DuckDB destination.
- dlt schema contracts apply per entity (`tables`, `columns`, `data_type`) with the modes
  `evolve`, `freeze`, `discard_row` and `discard_value`; `freeze` fails the load with a
  `DataValidationError` (dlt docs, *Schema and data contracts*).
- Airbyte: connectors and public repositories under the Elastic License 2.0, only the protocol
  under MIT (Airbyte license page). The `airbyte` (PyAirbyte) package requires Python `<3.13`.

## Decision

We will load the simulator's landing files into a `raw_olist` schema in the DuckDB warehouse
with **dlt**, from the `ingestion/` package, and dbt's Bronze models will read those raw tables
as dbt sources.

- **Schema contract:** `tables: evolve`, `columns: freeze`, `data_type: freeze`. A new table is
  allowed (that is how a new source arrives); a new, renamed or retyped column fails the load.
  Schema drift is therefore detected **at load**, by dlt, and the chaos manifest records the
  dlt contract as the expected detection for that scenario.
- **One batch, one load.** Each landing day is loaded with its `_batch_id`; reloading a day
  replaces that day's rows (idempotent), and dlt's `_dlt_load_id` is kept as an audit column next
  to the conventions' `_batch_id`, `_source_file` and `_loaded_at`.
- dlt's pipeline state lives under `data/` (git-ignored), never in the user's home directory, so
  a clean checkout means a clean state.
- dlt and dbt write to the same DuckDB file in sequence; Dagster runs one cycle at a time
  ([ADR-003](003-orchestration-with-dagster.md)).
- The skill `dbt-conventions` currently says Bronze reads landing files through `read_landing`.
  It is updated in the same change that adds the first Bronze model, so the example in the skill
  is real code.

## Consequences

- Easier: load history and schema changes are queryable tables; the same pattern serves files,
  APIs and the Databricks target; drift has one clear detection point.
- Harder: one more engine between the file and Bronze, so lineage now starts at the dlt
  resource; the dbt-conventions Bronze pattern and its architecture rule change; dlt's
  normalisation (names, nested data) must be checked against the Olist schema.
- To watch: dlt minor releases changing contract semantics (pinned through `uv.lock` and covered
  by a test that a renamed column fails the load); DuckDB write locks between dlt and dbt.

## Alternatives considered

### Keep dbt reading the files directly (ADR-001's original decision)
No extra dependency and the shortest path. It loses because load metadata would have to be
reconstructed from file paths, and the API-source scenario would need a second ingestion pattern
later anyway.

### Custom Python scripts
Full control and no dependency. It loses because we would rewrite incremental state, schema
inference, schema-change detection and load bookkeeping, which is exactly what dlt provides and
what a reviewer would ask why we rebuilt.

### Airbyte (platform or PyAirbyte)
The widest connector catalog. It loses on footprint (the platform is a set of services, not a
library), on license (connectors under ELv2, which restricts offering them as a managed
service), and on runtime (PyAirbyte requires Python `<3.13`, constraining the project's Python
upgrade path).
