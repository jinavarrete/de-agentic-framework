---
id: 2026-12-01_v0.1-foundation
status: IN_REVIEW
owner: human
approved_by: null  # first scope approved by maintainer, 2026-12-02; re-scope of 2026-12-04 awaits approval
autonomy: human-approval
---

# v0.1 Foundation + first agent

> **Re-scoped on 2026-12-04.** The release now ends with a minimal Quality agent measured against
> its non-LLM baseline, plus the first ROI ledger and executive one-pager, in five weeks. The
> first scope (foundation only, approved 2026-12-02) is in git history; Phase 0 of the plan was
> completed under it and stays valid. Decisions behind the change:
> [ADR-003](../../docs/adr/003-orchestration-with-dagster.md) (Dagster),
> [ADR-004](../../docs/adr/004-ingestion-with-dlt.md) (dlt),
> [ADR-005](../../docs/adr/005-agent-traces-with-opentelemetry.md) (traces),
> [ADR-006](../../docs/adr/006-business-layer.md) (business layer).

## Business case (Quality agent)

Template: [business-case.md](../../.claude/skills/spec-driven-workflow/references/business-case.md).

| Field | Content |
|---|---|
| Pain | A bad batch is caught by a failing test, but someone still has to work out what broke, why, which numbers it would have distorted, and what to do, before the morning's dashboards are trusted again. |
| Who feels it | The analytics engineer on call (triage time) and the business users of the Gold KPIs (decisions taken on wrong numbers, lost trust). |
| Today without the agent | Deterministic checks (dlt schema contract, dbt contracts and tests, statistical checks) detect the incident, and a rule table maps the failing check to a root-cause class. That is the non-LLM baseline in the evals. It does not estimate KPI impact or prepare the quarantine. |
| Value metric | Incidents per eval run that end with a correct root cause, a KPI-impact estimate within tolerance and a quarantine PR, without a human (eval `quality_v0_1`, scored against the chaos manifest). |
| Supporting metrics | Root-cause accuracy vs. baseline (eval); KPI-impact absolute error in percentage points vs. ground truth (eval); LLM cost per incident in USD (traces). |
| Assumptions | `manual_triage_minutes_per_incident`, `engineer_hourly_cost_usd` in `evals/assumptions.yaml`. Both `source: TBD` until T-36; owner: maintainer. |
| Cost budget | Proposed, to confirm at approval: USD 0.50 per agent run, enforced by the runtime; USD 5 per 3-run eval. |
| Success threshold | Root-cause accuracy above the rule-table baseline in the mean of 3 runs, at a cost per incident inside the budget. |
| Kill criterion | Root-cause accuracy not above the baseline, or cost per incident above budget, in the 3-run eval: the baseline ships as the detector and the agent is redesigned in v0.2. The result is published either way. |
| Decision owner | Maintainer, from the v0.1 ROI ledger. |

## Problem

Agents that build and repair pipelines can only be evaluated against a platform that behaves like
production: data that arrives every day, breaks in known ways, and a governed model whose
correctness can be checked mechanically. Without that world and its ground truth, any claim about
the agents is anecdotal. And a technically correct agent still has to show what it is worth to
the business that pays for it. Nothing of this exists yet beyond the repository foundation.

## Goals

1. A reviewer clones the repo and runs the platform end to end in under five minutes.
2. A deterministic simulator replays Olist day by day and injects three labelled incidents, with
   ground truth.
3. A governed lakehouse on DuckDB (dlt ingestion, Bronze → Silver → Gold, four business KPIs),
   orchestrated by Dagster, whose deterministic checks catch those incidents without any LLM: the
   non-LLM baseline.
4. A minimal Quality agent that explains each incident (root cause, KPI impact), quarantines the
   batch and prepares a PR, scored against the baseline over three runs.
5. The first ROI ledger and executive one-pager, every number traceable to an eval result or a
   named assumption.
6. Engineering foundations a senior reviewer expects: CI, typed code, ADRs, conventions.

## Out of scope

- Chaos scenarios beyond the three in R-4 (v0.2).
- Fix PRs that change models or SQL: in v0.1 the agent's PR quarantines a batch and carries the
  incident report (v0.2).
- MetricFlow, Evidence, elementary, OpenLineage and the Langfuse viewer (v0.2). KPI ratios are
  computed at read time in v0.1.
- The Insights agent (v0.2); the v0.1 one-pager is filled by deterministic code and reviewed by
  a human.
- The Builder, Analyst, Docs and orchestrator agents (v0.3+), the Databricks target (v0.5) and
  the MkDocs site.
- Agents pushing branches, opening PRs on GitHub or merging: the agent prepares a local branch
  and a PR description; pushing is a human action (CLAUDE.md non-negotiable 2).
- Dagster's web server and daemon in the run path: the demo and CI materialize in process.
- A synthetic data generator (unit tests use hand-written fixtures; see design notes).
- Release video and write-up (produced after the release, outside the repo's code).

## Requirements

- **R-1** `make setup` installs Python 3.12, locked dependencies and git hooks on a fresh clone,
  and runs `dbt parse` so Dagster can load the dbt assets.
- **R-2** `make data` downloads the Olist dataset from Kaggle using credentials from environment
  variables, verifies the dataset's license from Kaggle metadata, and writes only under `data/`.
- **R-3** The simulator replays Olist one business day at a time into
  `data/landing/<YYYY-MM-DD>/<table>.csv`, with configurable start date, number of days and seed.
  Same inputs and seed produce byte-identical output. For every batch it corrupts, it also writes
  the clean twin under `data/ground_truth/`, for evals only.
- **R-4** Three chaos scenarios, each recorded with its ground truth (what, where, which batch,
  expected detection, affected KPIs) in `chaos_manifest.json`:
  1. schema drift: a column renamed in one table for one batch, detected by the dlt schema
     contract (ADR-004);
  2. null spike: a key field mostly null in one batch, detected by a dbt test;
  3. duplicates: a fraction of rows resent in one batch, detected by reconciliation.
- **R-5** dbt project on DuckDB per ADR-001 and ADR-004: Bronze reads the dlt raw tables as
  sources, is idempotent per batch and carries the audit columns; Silver and Gold have enforced
  contracts, primary-key and relationship tests, `meta.grain` and `meta.pii` tags; Gold is the
  star schema of ADR-001 plus the KPI fact of R-13.
- **R-6** Re-loading or re-building a batch never duplicates rows (idempotency), proven by tests
  at the dlt and at the Bronze level.
- **R-7** Architecture rules C1–C8 of skill `dbt-conventions` run as pytest over `manifest.json`,
  with a known-findings registry (strict xfail) and a negative test proving a rule fails when it
  should. The skill and rule C3 are updated for Bronze reading dlt sources (ADR-004).
- **R-8** `make demo` runs data (if missing) → simulate → materialize the Dagster assets in
  process → baseline → Quality agent → ROI ledger and one-pager draft, and prints which check
  caught which scenario and what the agent concluded. Without `ANTHROPIC_API_KEY` it runs
  everything except the agent and says so.
- **R-9** CI runs lint, types, unit tests and a load of the Dagster definitions on every push and
  PR, and `dbt build` on the real dataset when the Kaggle secret is available (skipped with a
  notice otherwise, e.g. forks). CI never calls an LLM.
- **R-10** README v2, CLAUDE.md, ADR-001 to ADR-006 and DATA_LICENSE.md.
- **R-11** `ingestion/` loads each landing batch into the `raw_olist` schema with dlt, with the
  schema contract of ADR-004 (`tables: evolve`, `columns: freeze`, `data_type: freeze`) and dlt
  state under `data/`.
- **R-12** `orchestration/` defines Dagster assets for the dlt loads and dbt models, partitioned
  by batch day, a daily schedule, and a concurrency limit of one run (ADR-003).
- **R-13** Gold has a KPI fact at the grain of one row per purchase day and customer state, with
  additive components only: GMV, order count, delivered orders, late delivered orders, review
  score sum and review count. GMV, average ticket, late-delivery % and average review score are
  computed from them at read time.
- **R-14** A non-LLM baseline detector: runs the deterministic checks for a batch, maps each
  failure to a root-cause class with a versioned rule table, and writes a detection report in the
  same schema the agent uses.
- **R-15** A minimal Quality agent on the runtime of ADR-002, with typed tools only: read check
  results and dlt load info, walk dbt lineage, query the warehouse read-only, compute a KPI with
  and without a batch, quarantine a batch, and write a local branch plus a PR description. It
  cannot write outside its paths, push, or call tools it was not given.
- **R-16** Every agent run is traced as OpenTelemetry spans to `data/traces/<run_id>.jsonl`
  (ADR-005), and stops with a `budget_exceeded` outcome when its USD budget is reached.
- **R-17** An eval harness runs baseline and agent over the three scenarios N times (default 3),
  scores them against the chaos manifest and ground truth, and writes one results JSON per eval
  with per-run and aggregate values (mean, standard deviation), cost and latency.
- **R-18** `evals/assumptions.yaml` holds every non-measured input with value, unit, source and
  date; the ROI ledger is generated from eval results, traces and those assumptions, and labels
  each line measured or estimated (ADR-006).
- **R-19** The executive one-pager is generated as markdown from a template, the ledger and the
  Gold KPIs, and is published under `docs/reports/` only with a human review recorded in its
  front matter.

## Design notes

- Architecture and targets: [ADR-001](../../docs/adr/001-architecture-and-execution-targets.md);
  orchestration: [ADR-003](../../docs/adr/003-orchestration-with-dagster.md); ingestion and the
  schema contract: [ADR-004](../../docs/adr/004-ingestion-with-dlt.md); agent runtime and traces:
  [ADR-002](../../docs/adr/002-agent-runtime.md),
  [ADR-005](../../docs/adr/005-agent-traces-with-opentelemetry.md); business layer:
  [ADR-006](../../docs/adr/006-business-layer.md).
- ADR-002 adds the `anthropic` dependency "with the first agent". That decision is unchanged; the
  first agent now ships in v0.1, so the dependency arrives in week 3.
- Naming and model patterns: skill `dbt-conventions` (`brz_olist__*`, `slv_*`, `fct_*`, `dim_*`).
  The KPI fact is a periodic aggregate (`fct_daily_state_kpis`, name confirmed by
  `dbt-design-gate` in T-26) and stores no ratios, per `dimensional-modeling`.
- **Test data:** unit tests use a few hand-written CSV fixtures with the Olist schema and invented
  values (no license constraints, no network). Real data is used by `make demo`, the CI dbt job and
  the evals. Rejected: a full synthetic data generator (more code than the tests need); committing
  an Olist sample (raw data stays out of git).
- **Chaos scenarios** exercise three different detection paths: a load-time schema contract
  (drift), a data test (nulls), and a grain violation that only reconciliation catches
  (duplicates). The schema-drift path moved from the dbt contract to dlt with ADR-004.
- **KPI-impact ground truth** comes from the simulator's clean twin of each corrupted batch
  (R-3), with the KPIs recomputed by an independent Python function over CSVs, not by dbt or the
  agent.
- **The v0.1 eval is a smoke result, not a claim.** Three scenarios × three runs is a small
  sample; the results JSON and the one-pager say so. Scenario coverage grows in v0.2.
- **Downloader:** `kagglehub` versus a direct HTTPS call to the Kaggle API, decided in week 1
  with a one-line justification (skill `architecture-decision`).

## Open questions

- Simulator default window for `make demo` (number of days) that keeps the run under five minutes
  while still showing all three scenarios and the agent. Owner: implementer, week 2, measured not
  guessed.
- Whether the five-minute goal can include the agent's LLM calls, or the timed path is the
  baseline-only demo with the agent timed separately. Owner: maintainer, week 5, from measured
  timings.
- Default model per agent and the USD budget values in the business case. Owner: maintainer, at
  spec approval.
- Public sources for the two business assumptions. Owner: maintainer, week 5 (T-36).
