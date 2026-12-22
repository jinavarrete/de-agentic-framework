# v0.2 · Acceptance contract

[Scope](spec.md) · [Plan](plan.md). AC-3, AC-4 and AC-4a verified locally on fixtures.
AC-18 and AC-18a have partial evidence. Recovery and AC-25 are pending phase 3.

## AC-3 evidence · 2026-12-20

The [simulator tests](../../tests/test_simulator.py) compare relative paths and SHA-256
digests for all four scenarios across fresh roots. They also check sampling, source
integrity, untouched batches, the hidden twin and the hand-calculated fixture values.

Two local Olist duplicate replays for 2018-01-01 through 2018-01-03, seed 42, matched
across all 37 files. An independent multiset comparison against the original CSVs
found 233 eligible lines on January 2 and 24 extra copies worth BRL 2,592.51 before
deduplication. This measures simulated exposure, not a change in published GMV.

## Phase 2 evidence · 2026-12-20

- [Incident suite](../../tests/test_incidents.py). After publishing clean A, challenge
  the same baseline with three independent B deliveries. Remove the evaluator tree
  from the workspace before running. The header check rejects the missing price.
  A separate seeded dlt probe rejects the renamed column. The Bronze test reports
  eight null sellers. Raw detects one extra item worth BRL 10 before Silver runs.
  All three leave ten Silver items and BRL 100 in published Gold. No clean alert.
  An unmapped error yields an unknown diagnosis and no first publication.
- [Reader tests](../../tests/test_publication.py). A Windows reader stayed on the
  prior generation across promotion. A stale promotion was rejected. Simulating
  interruption immediately before file replacement preserved the prior pointer.
- [Engine parity](../../tests/test_orchestration.py). Dagster and CLI publish the
  same business rows. Replacing an earlier day preserves both the other day and the
  previous generation. The candidate matches a separate clean rebuild.
- The first Olist cohort had no review titles. Inference omitted the column and the
  Bronze projection failed before any publication. Added explicit nullable text hints
  and [regression coverage](../../tests/test_ingestion.py) for empty then populated fields.
- The corrected Olist run published January 1 (BRL 6,948.21). On January 2
  `raw.unique_item` rejected 24 injected copies with BRL 2,592.51 potential
  overstatement, matching the independent AC-3 reference. The daily query returned
  only January 1, unchanged, one day behind. A separate Dagster drift run with no
  baseline left the reader unavailable and identified the missing price column.

## Phase 2 closeout · 2026-12-22

Windows `make check` passed all 72 tests, formatting, lint and strict typing.
The two publication tests also passed on Ubuntu under WSL in a Linux temporary
directory using DuckDB 2.0.1 and pytest 9.2.0. Hosted CI remains pending.

On a temporary copy of the verified January 1 baseline, replayed January 2 from
Olist with seed 42 and the evaluator tree moved out of each workspace. Each
independent CLI attempt preserved CURRENT and reported one day of lag.

| Injected fault | Check | Observation | Seconds to block |
|---|---|---|---:|
| Renamed price column | Header preflight | Missing price | 0.4 |
| Missing seller IDs | Bronze dbt test | 187 rows | 134.8 |
| Duplicate items | Raw key reconciliation | 24 extra lines, BRL 2,592.51 exposure | 109.6 |

Times cover one local attempt per fault from candidate preparation to rejection,
excluding simulation, with other tests running. They do not measure recovery time.
Separate fixtures confirm zero exposure on canceled or unavailable orders and
unknown exposure when repeated prices conflict.

## Reproduction protocol

Use invented records for three consecutive days A/B/C, seed 42. Start each case in
a fresh workspace. Publish A, challenge B, recover B, then load C. Repeat the clean
control through both CLI and Dagster. Run a separate late correction to B after C.
For B use ten eligible items on ten orders at BRL 10 each, one purchase day and state.
The clean reference is BRL 100 and ten orders. A single exact repeat risks BRL 10 of
overstatement in a naive sum. Published GMV must never include that extra BRL 10.

Proposed Make inputs: WORKSPACE, START, DAYS, SEED, SCENARIO and CORRECTION.
Run `make inject-incident` with SCENARIO set to clean, drift, nulls or duplicates.
Run the pipeline against that workspace, then `make investigate`, `make recover`
with a maintainer-supplied corrected folder and `make reconcile`. Report explicit
status and nonzero exit on blocked ingestion or failed recovery. The evaluator alone
reads private labels. Keep a versioned, sanitized report with commit and input hashes.

| ID | Check | Expected | Origin |
|---|---|---|---|
| AC-3 | Generate twice in different roots. Compare sorted relative paths and SHA-256 of all CSVs, twins and manifest. | Byte equality. Changing seed can change sampled keys while preserving requested counts. Clean source unchanged. | Frozen input files, independent hashes and R-3 |
| AC-4 | Run each mutation alone and clean controls. | Drift blocked at header check and independently rejected by dlt. Eight null seller IDs fail the Bronze test. One repeated item fails Raw reconciliation. Three of three detected, zero clean alarms. | Hand-built ten-row fixture and private manifest |
| AC-4a | Inspect the rules-only evidence with private folders inaccessible. Test an unmapped check. | Same diagnosis without private files. No labels, raw IDs, customer content or source rows. Unknown cause blocks publication. | R-14 and v0.3 fair comparison requirement |
| AC-18 | Query published Silver and Gold before failure, while blocked and after correction. Repeat recovery. | A unchanged during failure, B quarantined. After recovery B totals BRL 100 and ten orders. Second recovery makes no business change. All six components and four KPIs match by day and state. | Hand totals above and independent computation from pristine CSVs |
| AC-18a | Simulate first-run failure, invalid correction, concurrent writer and interruption on either side of promotion. | No partial state. No baseline means unavailable. Failed repairs preserve prior data and original evidence. Second writer refused. Restart selects the last complete publication. | R-22 and single-writer contract |
| AC-25 | Interrupt after load, retry, then add one late BRL 5 item to an existing B order after C. Replay B twice. | B reaches BRL 105 for ten orders. A and C unchanged. No duplicate keys. Business rows match a clean full rebuild through both engines. | Independent corrected fixture and manual arithmetic |
| AC-25a | Force persistent transient failure and separately an invalid file. Use a controlled clock. | Three attempts with 1 s and 2 s delays then FAILED. Invalid file quarantined on first attempt. Lag warning at one day, zero after correction. Time real fixture recovery separately against the proposed 120 s target. | Proposed R-22 policy pending approval |

Compare sorted business rows across all Silver and Gold tables, excluding only generated
load metadata. Verify metadata separately against the registry. Compare money in cents
and derive ratios from unrounded components using v0.1 null and rounding rules.
Repeat the three cases on a documented eligible Olist window locally before release.
Record actual results, timings and limitations. Publish aggregate evidence only.
