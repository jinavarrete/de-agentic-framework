---
id: 2026-12-01_v0.1-foundation
status: IN_PROGRESS
owner: human
approved_by: maintainer, 2026-12-02
autonomy: human-approval
---

# v0.1 Foundation

## Problem

Agents that build and repair pipelines can only be evaluated against a platform that behaves like
production: data that arrives every day, breaks in known ways, and a governed model whose
correctness can be checked mechanically. Without that world and its ground truth, any claim about
the agents is anecdotal. Nothing exists yet.

## Goals

1. A reviewer clones the repo and runs the platform end to end in under five minutes.
2. A deterministic simulator replays Olist day by day and injects three labelled incidents.
3. A governed Bronze → Silver → Gold model on DuckDB whose contracts, tests and architecture
   rules catch those incidents without any LLM involved (the future baseline).
4. Engineering foundations a senior reviewer expects: CI, typed code, ADRs, conventions.

## Out of scope

- Any agent, LLM call or eval harness (v0.2+).
- MetricFlow metrics and the Evidence sites (v0.2).
- The Databricks target (v0.5) and the MkDocs site.
- Chaos scenarios beyond the three listed in R-4.
- Release GIF and LinkedIn post (produced after the release, outside the repo's code).
- Orchestration beyond `make` and a Python runner (ADR-001).

## Requirements

- **R-1** `make setup` installs Python 3.12, locked dependencies and git hooks on a fresh clone.
- **R-2** `make data` downloads the Olist dataset from Kaggle using credentials from environment
  variables, verifies the dataset's license from Kaggle metadata, and writes only under `data/`.
- **R-3** The simulator replays Olist one business day at a time into
  `data/landing/<YYYY-MM-DD>/<table>.csv`, with configurable start date, number of days and seed.
  Same inputs and seed produce byte-identical output.
- **R-4** Three chaos scenarios, each recorded with its ground truth (what, where, which batch,
  expected detection) in `chaos_manifest.json`:
  1. schema drift: a column renamed in one table for one batch;
  2. null spike: a key field mostly null in one batch;
  3. duplicates: a fraction of rows resent in one batch.
- **R-5** dbt project on DuckDB per ADR-001: Bronze idempotent per batch with audit columns;
  Silver and Gold with enforced contracts, primary-key and relationship tests, `meta.grain` and
  `meta.pii` tags; Gold is the nine-table star schema of ADR-001.
- **R-6** Re-running a batch never duplicates rows (idempotency), proven by a test.
- **R-7** Architecture rules C1–C8 of skill `dbt-conventions` run as pytest over `manifest.json`,
  with a known-findings registry (strict xfail) and a negative test proving a rule fails when it
  should.
- **R-8** `make demo` runs data (if missing) → simulate → build → check, and prints which check
  caught which injected scenario.
- **R-9** CI runs lint, types and unit tests on every push and PR, and `dbt build` on the real
  dataset when the Kaggle secret is available (skipped with a notice otherwise, e.g. forks).
- **R-10** README v1, CLAUDE.md, ADR-001, ADR-002 and DATA_LICENSE.md.

## Design notes

- Architecture, targets and Bronze-reads-files: [ADR-001](../../docs/adr/001-architecture-and-execution-targets.md).
- Naming and model patterns: skill `dbt-conventions` (`brz_olist__*`, `slv_*`, `fct_*`, `dim_*`).
- **Test data:** unit tests use a few hand-written CSV fixtures with the Olist schema and invented
  values (no license constraints, no network). Real data is used by `make demo`, the CI dbt job and
  the evals. Rejected: a full synthetic data generator (more code than the tests need); committing
  an Olist sample (raw data stays out of git).
- **Chaos scenarios** were chosen to exercise three different detection paths: a contract failure
  (schema drift), a data-test failure (nulls), and a grain violation that only reconciliation
  catches (duplicates).
- **Downloader:** `kagglehub` versus a direct HTTPS call to the Kaggle API, decided in Phase 1
  with a one-line justification (skill `architecture-decision`).

## Open questions

- Simulator default window for `make demo` (number of days) that keeps the run under five minutes
  while still showing all three scenarios. Owner: implementer, Phase 2, measured not guessed.
