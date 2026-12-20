# v0.2 · Acceptance contract

[Scope](spec.md) · [Plan](plan.md). AC-3 verified locally. AC-4, AC-18 and AC-25
and their subcases remain pending. Only the generation command is implemented.

## AC-3 evidence · 2026-12-20

The [simulator tests](../../tests/test_simulator.py) compare relative paths and SHA-256
digests for all four scenarios across fresh roots. They also check sampling, source
integrity, untouched batches, the hidden twin and the hand-calculated fixture values.

Two local Olist duplicate replays for 2018-01-01 through 2018-01-03, seed 42, matched
across all 37 files. An independent multiset comparison against the original CSVs
found 233 eligible lines on January 2 and 24 extra copies worth BRL 2,592.51 before
deduplication. This measures simulated exposure, not a change in published GMV.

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
