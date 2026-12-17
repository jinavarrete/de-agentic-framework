# v0.1 acceptance matrix

These are planned checks. Use independent inputs for expected values. Migrated IDs
remain in [later release criteria](../release-criteria.md).

| ID | Req | Check | Expected | Origin |
|---|---|---|---|---|
| AC-1 | R-1, R-8 | Fresh clone, setup then timed fixture demo | Setup succeeds including dbt parse. Demo exits 0 in under five minutes after setup. Record machine and both timings | Local demo goal |
| AC-2 | R-2 | `make data` | nine Olist CSVs under `data/raw/`; license reported by Kaggle metadata matches DATA_LICENSE.md | Kaggle dataset metadata at download time |
| AC-5 | R-5 | Row counts of `fct_orders` and `fct_order_items` after a full clean snapshot | equal to the raw `orders` and `order_items` row counts | Independent count over the raw CSVs, no dlt or dbt involved |
| AC-6 | R-6 | Load and build the same batch twice; count rows per `_batch_id` in `raw_olist` and in Bronze | unchanged after the second run, at both levels | Idempotency requirement |
| AC-7 | R-7 | Architecture tests, plus a fixture model that violates C1 and one where Bronze reads a non-dlt source (C3) | suite green; each fixture makes its rule fail | Rule definitions in skill `dbt-conventions` |
| AC-9 | R-10 | Fresh-context review of README with lens `comprehension` | no blocker findings | Skill `isolated-review` |
| AC-10 | all | Confidential-terms hook over all files | 0 matches | Local denylist |
| AC-11 | R-11 | Load a fixture batch where one column is renamed, one where a column changes type, and one that adds a new table | rename and type change fail with dlt's `DataValidationError` and load no rows of that table; the new table loads | ADR-004 schema contract (`tables: evolve`, `columns: freeze`, `data_type: freeze`) |
| AC-12 | R-13 | KPI components of the Gold KPI fact after a full clean load, per day and state, compared with an independent Python function over the raw CSVs | equal (sums to the cent, counts exact) for every day and state | Independent computation over the raw CSVs, no dlt or dbt involved |
| AC-8 | R-9 | Trusted and fork CI runs | Both run quality, definitions and fixture build. Only trusted job with credentials runs full data. Others log skip. Zero model calls | CI policy |
| AC-19 | R-8 | Disconnect network and unset credentials after setup. Run demo twice, then introduce a reconciliation mismatch | Four stable metrics, no external calls, mismatch exits nonzero with failing metric | Fixture oracle |
| AC-22 | R-12, R-20 | Run days A and B via CLI and Dagster, then backfill A | Same sorted business rows as full rebuild, B unchanged. Daily partitions and schedule load, maximum one active run | Independent input totals and schedule definition |
| AC-23 | R-13, R-21 | One eligible late order, items 10 and 20, reviews 3 and 5, canceled order worth 90. Also test missing delivery and review data | GMV 30, ticket 30, late rate 100%, mean score 4. Empty denominators yield null | Hand calculation |
| AC-24 | R-2, R-8 | Run full demo after fixture demo, then deny access to a missing download | Separate outputs, nine real inputs verified, missing credentials yield clear failure | Input manifest and workspace paths |
