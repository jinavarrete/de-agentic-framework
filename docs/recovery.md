# Daily recovery · v0.2

## Reproduce a failure and verify the repair

Run from the repository root after setup. Use a fresh directory for each demo.
The default fixture contains two purchase dates and ten BRL 10 orders per date.

```sh
make recovery-demo WORKSPACE=data/demo-recovery SCENARIO=duplicates
```

The demo publishes day A, rejects B, validates the quarantined checksums, then
uses a separately generated clean delivery for B. A fresh DuckDB rebuild supplies
the reference. The demo compares all 19 business tables in both directions using
EXCEPT ALL, repeats the correction and checks again. The console includes an
expected failure for the null scenario. Check the process exit code and summary.json.

To rehearse each fault on a local Olist snapshot obtained with `make data`, run

```sh
make recovery-demo SOURCE=data/raw START=2018-01-01 SCENARIO=drift WORKSPACE=data/rehearsal-drift
make recovery-demo SOURCE=data/raw START=2018-01-01 SCENARIO=nulls WORKSPACE=data/rehearsal-nulls
make recovery-demo SOURCE=data/raw START=2018-01-01 SCENARIO=duplicates WORKSPACE=data/rehearsal-duplicates
```

Use ENGINE=dagster for the baseline and recovery steps. The demonstration invokes
the CLI batch code for the expected rejection so it can inspect the original check.
A full run copies reference files and keeps intermediate generations. Allow several
minutes and several GB per real scenario. Keep the workspace local and private.

## Operator walkthrough

The following commands use invented records. Use separate directories for the
bad delivery and the replacement. Run each line individually. The daily command
should stop with a nonzero exit code on January 2.

```sh
make inject-incident WORKSPACE=data/incident SCENARIO=duplicates DAYS=2
make inject-incident WORKSPACE=data/replacement SCENARIO=clean DAYS=2
uv run python -m orchestration daily --engine cli --root data/incident --start 2018-01-01 --end 2018-01-02
make investigate WORKSPACE=data/incident
make recover WORKSPACE=data/incident START=2018-01-02 CORRECTION=data/replacement/data/landing/2018-01-02
make reconcile WORKSPACE=data/incident
uv run python -m devtools.query --root data/incident --workspace daily "select purchase_day, gmv, order_count from fct_daily_state_kpis order by 1"
```

Expect two BRL 100 days, ten orders each. Run the same recover command again.
An identical delivery produces UNCHANGED and rechecks the published database
without advancing CURRENT. Without WORKSPACE, make reconcile keeps its v0.1
snapshot behavior. The Python equivalents for daily recovery and verification are

```sh
uv run python -m orchestration recover --root data/incident --engine dagster --start 2018-01-02 --correction data/replacement/data/landing/2018-01-02
uv run python -m orchestration reconcile --root data/incident
```

For a late item, supply the **complete updated partition** for its original purchase
date. Preserve previously published orders. All nine files are required, and related
items, payments and reviews must belong to orders in that delivery. The producer
is responsible for completeness, including details whose absence cannot be detected
from a single delivery. Never use the evaluator's clean twin as a correction.
The path check for ground_truth is a guard against accidental misuse, not a sandbox.

## Failure and audit semantics

All paths below are relative to WORKSPACE/data/daily.

- CURRENT selects the verified database. Open readers retain the old generation.
  A crash after promotion can leave a missing receipt. Inspect CURRENT, run
  reconciliation and resubmit the same correction to confirm it without reloading.
- incidents/<attempt>/quarantine/ holds independent copies of available input files
  and a SHA-256 manifest with the reason. The source stays in place. Keep these
  originals unchanged and request a new delivery rather than editing the evidence.
- status.json records QUARANTINED on a rejected delivery or FAILED on retry exhaustion.
  Timeout, connection, interruption and subprocess timeout exceptions use at most
  three attempts with delays of one and two seconds. Each retry starts from the
  last verified generation under the same lock. Process termination needs a new run.
- LAST_FAILURE points to the most recent failure even after resolution. open/<date>
  records the first unresolved incident for that date. A failed repair gets its own
  evidence without replacing that original link.
- LAST_RECEIPT selects receipts/<id>.json. Check the generation against CURRENT.
  elapsed_seconds covers the local processing attempt, including retries.
  incident_to_publication_seconds also includes time waiting for the first valid
  replacement. The 120-second local target applies only to the small fixture.
  Check lag_days and the open directory together for missing historical batches.
- For future diagnosis experiments, expose only the sanitized evidence.json from
  an incident. Keep diagnosis.json, status, receipts, private twins, raw logs and
  quarantined files outside investigator access. These rehearsal cases are development
  examples and must stay out of the v0.3 held-out benchmark.

See the [acceptance record](../specs/2026-12-20_v0.2-reliability/acceptance.md)
and [publication decision](adr/009-daily-publication.md).
