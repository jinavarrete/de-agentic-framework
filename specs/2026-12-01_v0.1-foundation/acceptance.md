# v0.1 Foundation + first agent: acceptance

Expected values never come from the system under test (skill `data-reconciliation`). Re-scoped
on 2026-12-04: AC-1 to AC-10 keep their IDs (AC-4 and AC-6 updated for dlt), AC-11 onwards are new.

| ID | Req | Check | Expected | Origin |
|---|---|---|---|---|
| AC-1 | R-1, R-8 | `git clone` + `make setup` + `make demo` on a clean machine, timed | exit 0, total < 5 min (excluding the one-time download); whether the agent's LLM calls are inside the timed path is the open question of the spec | Release goal in the README roadmap |
| AC-2 | R-2 | `make data` | nine Olist CSVs under `data/raw/`; license reported by Kaggle metadata matches DATA_LICENSE.md | Kaggle dataset metadata at download time |
| AC-3 | R-3 | Run the simulator twice with the same seed and window; hash the landing and ground-truth folders | identical hashes | Determinism requirement |
| AC-4 | R-4, R-14 | For each scenario in `chaos_manifest.json`, the check named in `expected_detection` fails on its batch: the dlt contract for drift, the dbt test for nulls, reconciliation for duplicates | 3 of 3 detected by the named check, 0 failures on batches without injected chaos | The chaos manifest (ground truth we injected) |
| AC-5 | R-5 | Row counts of `fct_orders` and `fct_order_items` after a full clean replay | equal to the raw `orders` and `order_items` row counts | Independent count over the raw CSVs, no dlt or dbt involved |
| AC-6 | R-6 | Load and build the same batch twice; count rows per `_batch_id` in `raw_olist` and in Bronze | unchanged after the second run, at both levels | Idempotency requirement |
| AC-7 | R-7 | Architecture tests, plus a fixture model that violates C1 and one where Bronze reads a non-dlt source (C3) | suite green; each fixture makes its rule fail | Rule definitions in skill `dbt-conventions` |
| AC-8 | R-9 | CI on the first push and on a PR | quality job green, including the Dagster definitions load; dbt job green with the secret, skipped with a notice without it; no LLM call in any job | Workflow definition |
| AC-9 | R-10 | Fresh-context review of README with lens `comprehension` | no blocker findings | Skill `isolated-review` |
| AC-10 | all | Confidential-terms hook over all files | 0 matches | Local denylist |
| AC-11 | R-11 | Load a fixture batch where one column is renamed, one where a column changes type, and one that adds a new table | rename and type change fail with dlt's `DataValidationError` and load no rows of that table; the new table loads | ADR-004 schema contract (`tables: evolve`, `columns: freeze`, `data_type: freeze`) |
| AC-12 | R-13 | KPI components of the Gold KPI fact after a full clean load, per day and state, compared with an independent Python function over the raw CSVs | equal (sums to the cent, counts exact) for every day and state | Independent computation over the raw CSVs, no dlt or dbt involved |
| AC-13 | R-17 | `make eval RUNS=3` | one results JSON with, for agent and baseline, per run and as mean and standard deviation: detection precision and recall, root-cause accuracy, KPI-impact absolute error, cost and latency; an independent script recomputes every aggregate from the per-run records and every score from the manifest labels | Chaos manifest labels; README roadmap ("precision/recall vs. baseline over 3 runs published"). No minimum score: a losing result is published |
| AC-14 | R-3, R-15 | For each scenario, the ground-truth KPI impact the eval uses, against a recomputation from the clean twin and the corrupted batch | equal to 1e-9 | Simulator clean twin plus the independent KPI function of AC-12 |
| AC-15 | R-15 | Agent run with a fake `ModelClient` scripted to request: a write outside the agent's paths, a `git push`, a tool not in its registry | each request refused and recorded in the trace; no file written, no push, no tool executed | ADR-002 (scoped tools); CLAUDE.md non-negotiable 2 |
| AC-16 | R-16 | Fake `ModelClient` whose first call's reported usage costs more than the run budget under the versioned price table | run ends with outcome `budget_exceeded` after that call; no further model call | ADR-002 (budget enforcement) |
| AC-17 | R-16 | Fake `ModelClient` scripted to make k model calls and m tool calls; read `data/traces/<run_id>.jsonl` | 1 root span, k model-call spans whose model id and token counts equal the fake client's own records, m tool-call spans | The fake client's counters (independent of the tracer) |
| AC-18 | R-15 | Count rows in Silver and Gold, quarantine a batch, un-quarantine it, count again | quarantined: the batch's rows absent from Silver onwards; after un-quarantine: counts equal to those measured before | Counts taken before the operation |
| AC-19 | R-8 | `make demo` with `ANTHROPIC_API_KEY` unset | exit 0; baseline detection report printed; an explicit notice that the agent was skipped | R-8 |
| AC-20 | R-18 | Ledger generator test with an assumption lacking `source`; inspect a generated ledger | generator fails naming the key; every ledger line is labelled `measured` or `estimated` and references an eval result id or an assumption key | ADR-006 |
| AC-21 | R-19 | Consistency check over a generated one-pager; publish attempt without review fields | every number in the one-pager is found in the ledger or the eval results; publishing without `reviewed_by` and `reviewed_on` fails | ADR-006 |
