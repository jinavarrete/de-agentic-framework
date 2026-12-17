---
id: 2026-12-01_v0.1-foundation
status: IN_PROGRESS
owner: human
approved_by: maintainer (explicit approval, 2026-12-17)
autonomy: human-approval
---

# v0.1 · Reproducible local data pipeline

Revised 2026-12-17. Phase 0 remains complete. Requirement IDs stay stable across
[future releases](../release-criteria.md). The [roadmap](../../ROADMAP.md) records deferred scope.

## Problem and goal

A reviewer needs to reproduce daily e-commerce metrics and verify whether joins or retries
inflate revenue. Deliver a local pipeline with independently checked results before adding
failure simulation or an investigator. A clean checkout must support a small offline run
after setup and an optional full Olist run.

## Requirements

- **R-1** `make setup` installs Python 3.12, locked dependencies and git hooks on a fresh clone,
  and runs `dbt parse` so Dagster can load the dbt assets.
- **R-2** `make data` downloads the Olist dataset from Kaggle using credentials from environment
  variables, verifies the dataset's license from Kaggle metadata, and writes only under `data/`.
- **R-5** dbt project on DuckDB per ADR-001 and ADR-004: Bronze reads the dlt raw tables as
  sources, is idempotent per batch and carries the audit columns; Silver and Gold have enforced
  contracts, primary-key and relationship tests, `meta.grain` and `meta.pii` tags; Gold is the
  star schema of ADR-001 plus the KPI fact of R-13.
- **R-6** Re-loading or re-building a batch never duplicates rows (idempotency), proven by tests
  at the dlt and at the Bronze level.
- **R-7** Architecture rules C1–C8 of skill `dbt-conventions` run as pytest over `manifest.json`,
  with a known-findings registry (strict xfail) and a negative test proving a rule fails when it
  should. The skill and rule C3 are updated for Bronze reading dlt sources (ADR-004).
- **R-10** Accurate README, ROADMAP.md, CLAUDE.md, ADR-001 to ADR-006 and DATA_LICENSE.md.
- **R-11** `ingestion/` loads each landing batch into the `raw_olist` schema with dlt, with the
  schema contract of ADR-004 (`tables: evolve`, `columns: freeze`, `data_type: freeze`) and dlt
  state under `data/`.
- **R-12** `orchestration/` defines Dagster assets for the dlt loads and dbt models, partitioned
  by batch day, a daily schedule, and a concurrency limit of one run (ADR-003).
- **R-13** Gold has a KPI fact at the grain of one row per purchase day and customer state, with
  additive components only: GMV, order count, delivered orders, late delivered orders, review
  score sum and review count. GMV, average ticket, late-delivery % and average review score are
  computed from them at read time.
- **R-8** `make demo` loads invented fixtures representing all nine source schemas, builds
  models through Dagster in process, reconciles and prints the four KPIs. No download,
  service, secret or model call. Fail with a useful message on a mismatch. `make demo-full`
  uses R-2 and runs the same logic in a separate workspace. Never silently replace real data.
- **R-9** CI runs lint, types, tests, Dagster definitions load and the fixture build on pushes
  and PRs. Run the full dataset job only with trusted credentials. Explain skips. No LLM in CI.
- **R-20** Separate source selection and orchestration from batch processing. A CLI and
  Dagster call the same functions with an explicit batch ID, date, input and target.
  Process a second day incrementally and support a bounded backfill without changing other days.
- **R-21** Define GMV as item prices excluding freight for non-canceled, non-unavailable
  orders with items. Count these orders once for average ticket. Count late deliveries
  when the actual customer delivery date exceeds the estimated date, using delivered orders
  with both dates. Count each scored review once per order and review ID. Use eligible orders
  for all measures. Aggregate items and reviews separately before joining. Use source-local
  calendar dates, decimal amounts and null for undefined ratios. Document exclusions in dbt.

## Boundaries

Use invented values in test code, write generated CSVs under ignored paths and keep real
data out of git. Separate the independent CSV oracle from production SQL and transformations.
The metric conventions in R-21 are proposed project definitions for review. Keep all orders
in the base facts even when excluded from KPIs.

[ADR-001](../../docs/adr/001-architecture-and-execution-targets.md),
[ADR-003](../../docs/adr/003-orchestration-with-dagster.md) and
[ADR-004](../../docs/adr/004-ingestion-with-dlt.md) guide implementation.
Daily replay and quarantine start in v0.2. Model calls, cloud resources and ROI reporting
are outside v0.1. See the [plan](plan.md) and [acceptance matrix](acceptance.md).
