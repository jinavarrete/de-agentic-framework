---
id: 2026-12-20_v0.2-reliability
status: IN_PROGRESS
owner: human
approved_by: maintainer (explicit approval, 2026-12-20)
autonomy: human-approval
---

# v0.2 · Reliability and recovery

[Plan](plan.md) · [Acceptance](acceptance.md) · [Release requirements](../release-criteria.md)

## Business case

| Field | Proposal |
|---|---|
| Pain | A retry can repeat sales lines while the dashboard still looks plausible. |
| Who feels it | Sales analysts need a trusted total. On-call engineers need evidence and a safe replay. |
| Today without the agent | v0.1 reconciles after writing. v0.2 establishes the rules-only baseline for v0.3. |
| Value metric | Contaminated publications per controlled incident, from the publication history. |
| Supporting metrics | Clean batches blocked (count), time to restored publication (seconds), potential GMV overstatement (BRL) from eligible repeated lines. |
| Assumptions | No ROI assumptions. The fixtures test correctness, not production incidence rates. |
| Cost budget | Zero LLM calls and zero model spend. No provider dependency. |
| Success threshold | Zero contaminated releases and zero clean alarms in the defined suite. All corrected batches match the independent reference. |
| Kill criterion | Any failed isolation or parity check blocks release. Retain the previous verified version. |
| Decision owner | Repository maintainer, after reviewing the recovery evidence. |

## Problem

[The current pipeline](../../orchestration/pipeline.py) writes to a workspace before
verification. Suppressing KPI output cannot protect someone querying that database.
[Silver](../../dbt_project/models/silver/slv_order_items.sql) can also collapse
identical items. The same duplicate in the CSV and Raw can pass a row-count comparison.

## Goals

Protect published Silver and Gold, identify the failing batch, and prove corrected replay
without giving the investigator an answer key. Keep the local DuckDB stack, single writer,
CLI and Dagster. Reuse the four KPI definitions and UTC calendar convention from v0.1.

## Requirements

### R-3 · Deterministic daily replay

Replay a consecutive range of purchase dates from a fixed Olist snapshot or offline
fixture. Pin input hashes, start date, day count, seed and simulator version. Group orders
by purchase day and attach their items, reviews, payments and customers by key.
Repeat reference data (products, sellers, translations and geolocation) unchanged.
Preserve the nine [source filenames and headers](../../ingestion/sources.py) under
`data/landing/YYYY-MM-DD/`. Reject unsupported windows with missing or empty files
before writing, consistent with v0.1. This models purchase cohorts, not historical arrival times.

### R-4 · One fault per batch

Start from a verified clean day. Use a stable key ordering and seeded sampling without
replacement. Reject insufficient inputs. The following intensities are proposed fixture defaults.

| Fault | Mutation on day B | Required evidence |
|---|---|---|
| Schema drift | Rename order_items.price to item_price | Header rejection before writes plus a separate dlt frozen-column failure against a clean seeded schema |
| Null spike | Blank seller_id on 80% of order items, rounded up | Named dbt not-null failure on Bronze before joins |
| Duplicate items | Append exact copies of 10% of eligible item rows, rounded up | Raw reconciliation on (order_id, order_item_id) within the batch before Silver DISTINCT |

Keep preflight validation enabled. A direct isolated loader test proves the
[dlt contract](../../docs/adr/004-ingestion-with-dlt.md) separately. Record which layer actually fired.
Check duplicate item keys even if CSV and Raw counts agree. Distinct items in one order are valid.

Write pristine affected batches under `data/ground_truth/<run>/<date>/` and a deterministic
`chaos_manifest.json` there at run level. Record seed, input hashes, mutation, batch, table,
field, affected count, expected check and KPI exposure. Exclude clocks and random IDs.
Only the simulator and evaluator can access these files. Never use twins as repair input.

### R-14 · Rules and evidence

Version a deterministic check-to-cause mapping. Capture batch, attempt, UTC time, rule
version, check, affected assets, aggregate evidence, exposed KPIs and safe next action.
Unknown failures block publication and return an explicit unknown cause. Keep the
sanitized diagnostic input separate from rule outputs, injected labels and later recovery
results. v0.3 must be able to give both investigators identical pre-diagnosis evidence.

Report potential duplicate GMV as the sum of excess eligible item prices in BRL,
excluding freight, canceled and unavailable orders. Separately report actual published
change, freshness and the missing batch. A blocked load can leave stale figures even
when the change is zero. Report unknown impact if the evidence is insufficient.

### R-22 · Isolation and recovery

Under the existing workspace lock, build an isolated candidate from the last verified
state and immutable batch inputs. Include dlt state, input registry and DuckDB in the
same generation. Only expose a consistent generation after all checks pass. Preserve
the previous one. On first failure with no baseline, report unavailable. Prevent stale
candidates overwriting newer corrections. Readers must see either complete generation.

Quarantine invalid inputs with checksums and a reason. Preserve originals for audit.
Accept a separately supplied corrected partition, validate, replace the affected day
and reconcile all groups before promotion. Repeating the same correction is idempotent.
Handle late records as full corrected partitions. Do not unconditionally append them.

Proposed policy: no automatic retries for invalid data. Retry transient failures twice
after the initial attempt, waiting 1 then 2 seconds. Exhaustion ends in FAILED.
Expose the last published purchase day and lag against the requested window end.
Proposed local targets: zero missing days after recovery, warning at one missing day,
verified publication within 120 seconds of receiving a valid correction on the small
fixture. Measure incident-to-recovery separately, including operator wait. These are
test targets, not production commitments.

## Out of scope

No LLM, benchmark scoring, automatic source fixes, streaming, additional fault classes,
cloud services, cross-engine parity or dashboards. No new orchestrator or data quality
framework. Only the supported publication interface is protected. Private candidate
databases are never valid downstream inputs.

## Approved design decisions

The maintainer approved the scope and design on 2026-12-20.

1. Prefer an isolated generation and atomic pointer over editing published tables and
   attempting rollback. Validate file handling on Windows and Linux before choosing
   the mechanism in an ADR. Include reader migration and disk overhead.
2. Keep header preflight plus isolated dlt proof. Detect duplicates before Silver.
3. Separate private truth from investigator evidence. Use the specified fixture sizes,
   retry limits and local targets. Review any changes before acceptance testing.
