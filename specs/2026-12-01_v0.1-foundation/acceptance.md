# v0.1 Foundation: acceptance

Expected values never come from the system under test (skill `data-reconciliation`).

| ID | Req | Check | Expected | Origin |
|---|---|---|---|---|
| AC-1 | R-1, R-8 | `git clone` + `make setup` + `make demo` on a clean machine, timed | exit 0, total < 5 min (excluding the one-time download) | Release goal in the README roadmap |
| AC-2 | R-2 | `make data` | nine Olist CSVs under `data/raw/`; license reported by Kaggle metadata matches DATA_LICENSE.md | Kaggle dataset metadata at download time |
| AC-3 | R-3 | Run the simulator twice with the same seed and window; hash the landing folder | identical hashes | Determinism requirement |
| AC-4 | R-4 | For each scenario in `chaos_manifest.json`, the check named in `expected_detection` fails on its batch | 3 of 3 detected, 0 failures on batches without injected chaos | The chaos manifest (ground truth we injected) |
| AC-5 | R-5 | Row counts of `fct_orders` and `fct_order_items` after a full clean replay | equal to the raw `orders` and `order_items` row counts | Independent count over the raw CSVs, no dbt involved |
| AC-6 | R-6 | Build the same batch twice; count rows per `_batch_id` in Bronze | unchanged after the second run | Idempotency requirement |
| AC-7 | R-7 | Architecture tests, plus a fixture model that violates C1 | suite green; the fixture makes the rule fail | Rule definitions in skill `dbt-conventions` |
| AC-8 | R-9 | CI on the first push and on a PR | quality job green; dbt job green with the secret, skipped with a notice without it | Workflow definition |
| AC-9 | R-10 | Fresh-context review of README with lens `comprehension` | no blocker findings | Skill `isolated-review` |
| AC-10 | all | Confidential-terms hook over all files | 0 matches | Local denylist |
