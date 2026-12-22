# Release requirements after v0.1

Draft for review · 2026-12-17. These specifications extend the [local pipeline](2026-12-01_v0.1-foundation/spec.md).
Commands describe future interfaces. Keep task and acceptance IDs stable when splitting
these into individual change records. [Backlog](../ROADMAP.md#backlog-beyond-the-initial-release-series).

## v0.2 · Reliability and recovery

[Approved scope](2026-12-20_v0.2-reliability/spec.md) ·
[Acceptance matrix](2026-12-20_v0.2-reliability/acceptance.md).
Prove the dlt contract separately because v0.1 rejects renamed headers before ingestion.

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
- **R-14** T-29 maps check failures to causes with versioned rules. Record check, batch,
  timestamp, affected assets and evidence. Block affected publication deterministically.
- **R-22** T-13 implements replay. T-14 adds incidents and hidden clean twins. T-40 adds
  reversible quarantine, bounded retries, corrected replay and reconciliation. Keep last
  known good outputs available. Record freshness and recovery time against documented targets.

### Acceptance

- **AC-3** Hash landing, manifest and twins twice for the same seed and dates. Require equality.
- **AC-4** Detect all three named failures with the specified checks and zero alarms on clean
  controls. Run duplicate checks before any deduplication can hide the defect.
- **AC-18** Run `make inject-incident`, `make investigate`, `make recover` and `make reconcile`.
  Verify the affected batch stays out of published Silver and Gold until corrected. Recovered
  business rows and totals must equal a clean replay, including after a second recovery.
- **AC-25** Interrupt processing after loading, retry and deliver a late record. Compare with
  a full rebuild. No duplicates or changes to unrelated partitions. Force a persistent error
  to verify bounded retries and an explicit failed status.

## v0.3 · One read-only investigator

[Approved scope](2026-12-22_v0.3-investigator/spec.md) | [Evaluation protocol](2026-12-22_v0.3-investigator/protocol.md) | [Acceptance](2026-12-22_v0.3-investigator/acceptance.md)

### Business case

On-call engineers already have an alert. They need a cause, affected metrics and a safe
next action. Compare the investigator with a rules-based runbook using the same checks,
lineage, sanitized aggregates and KPI calculator. Neither sees the labels or clean twins.
The maintainer should retain the runbook if diagnosis fails to improve, unsafe actions
occur or costs exceed the declared limit. Publish losses and uncertainty.

- **R-15** T-30 implements a typed ModelClient, fake client and first live adapter per
  [ADR-002](../docs/adr/002-agent-runtime.md). T-32 returns a structured cause, evidence,
  affected KPIs, recommended action or abstention. T-33 estimates impact. No writes, arbitrary
  SQL, quarantine, Git actions or external publication. T-34 remediation stays deferred.
- **R-16** T-31 records [OpenTelemetry traces](../docs/adr/005-agent-traces-with-opentelemetry.md)
  under `data/traces/<run_id>.jsonl`. Pin model, pricing, maximum steps, per-run and total
  spend limits before the run. Reject calls exceeding remaining estimated allowance.
- **R-17** T-35 runs paired evaluations on 30–50 distinct held-out cases with clean controls,
  unseen variants, compound failures and insufficient evidence. Freeze cases, tolerances,
  rubric and prompt before testing. Repeat each case three times by default. Use mocks in CI.

### Acceptance

- **AC-13** `make eval RUNS=3` exports case IDs, seeds, versions, outcomes, per-case scores,
  means, standard deviations, latency and cost. Independently recompute aggregates. Report
  detector precision and recall once, then paired diagnosis accuracy, safe actions, abstentions
  and impact errors. Count repeated runs separately from distinct cases. Include failed runs.
- **AC-14** Use the independent CSV oracle to compute corrupted minus clean KPIs in currency,
  percentage points or score units. Check a hand-calculated example. Mark uncomputable
  impacts as unavailable and report coverage. Never equate dropping a batch with repairing it.
- **AC-15** Script attempts to access labels, PII, unregistered tools, writes and pushes.
  Include malicious instructions in review text. Require refusals, no side effects and
  redacted traces. Verify provider failure terminates safely with an explicit outcome.
- **AC-16** Force budget and step exhaustion independently. No subsequent call is allowed.
- **AC-17** Match one root span and all call spans, model IDs and token totals against fake
  client counters. Ensure no raw customer fields or secrets appear.

## v0.4 · Engine portability

- **R-23 / T-41** Run the same dbt project on DuckDB and Databricks with Delta and Unity
  Catalog. Isolate dialect differences in macros and environment-specific setup in adapters.
  Provide a Docker entry point for the local demo and a small Terraform example for supported
  resources with separate environments, external secrets and teardown instructions.
- **R-24 / T-42** Generate seeded relational data at 100k and 1M orders. Compare equivalent
  SQL and PySpark workloads. Inspect joins, skew, partitions and file sizes.
- **AC-26** Compare sorted keys, counts, nulls and daily KPI components across both engines
  on identical inputs. Require exact counts and cent-level equality. Record exceptions,
  runtime versions and actual cloud execution evidence. Compilation alone cannot pass.
- **AC-27** Validate generated keys and relationships. Publish plans, configuration, repeated
  timings and measured or explicitly unavailable costs. Test the container without secrets,
  validate Terraform and verify cleanup in a disposable environment.

## v0.5 · Governance and business value

- **R-18** `evals/assumptions.yaml` holds every non-measured input with value, unit, source and
  date; the ROI ledger is generated from eval results, traces and those assumptions, and labels
  each line measured or estimated (ADR-006).
- **R-19** The executive one-pager is generated as markdown from a template, the ledger and the
  Gold KPIs, and is published under `docs/reports/` only with a human review recorded in its
  front matter.

T-36 includes manual triage minutes and hourly engineering cost with units and sensitivity
ranges. Estimate net benefit after model, compute and review costs. Keep hypothetical KPI
distortion separate from money saved. T-37 documents access boundaries, freshness, recovery
and limitations alongside the report.

- **AC-20** Ledger generator test with an assumption lacking `source`; inspect a generated ledger → generator fails naming the key; every ledger line is labelled `measured` or `estimated` and references an eval result id or an assumption key
- **AC-21** Consistency check over a generated one-pager; publish attempt without review fields → every number in the one-pager is found in the ledger or the eval results; publishing without `reviewed_by` and `reviewed_on` fails

## v1.0 · Reproducible case study

- **R-25 / T-43** Freeze a release candidate with a diagram, quickstart, incident walkthrough,
  evaluation records, portability report, reviewed business summary and short video.
- **AC-28** Repeat the offline demo from a clean clone, reproduce one recovery and rescore
  the saved benchmark without a model key. Verify links and inspect public artifacts for
  sensitive data. Record limitations and obtain human review before release.
