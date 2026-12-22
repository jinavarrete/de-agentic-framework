# v0.2 · Delivery plan

[Scope](spec.md) · [Checks](acceptance.md). Approved in 857c1a6.
The [simulator](../../simulator/README.md), [daily controls](../../docs/orchestration.md) and [recovery demo](../../docs/recovery.md) are available locally.

## 1. Establish the controls (2–3 days)

- [x] T-13 (R-3) Build the seeded replay, stable manifests and clean A/B/C fixtures.
- [x] T-14 (R-4) Add one mutation per run, private twins and independent expected values.

2026-12-20 commit a5d8da4. [AC-3](acceptance.md) passed. All four Make scenarios
generated three daily batches.

Verify with `make inject-incident` for each scenario and AC-3. Roll back by switching
back to the unchanged fixture workspace. Keep test artifacts isolated from source data.

## 2. Protect readers and diagnose (3–4 days)

- [x] T-40a (R-22) Review an ADR for candidate isolation, promotion, crash recovery and
  reader migration. Prove file handling with a reader open before wiring both entry points.
- [x] T-29 (R-14, R-4) Add detection before deduplication, dbt checks, rules and evidence
  redaction. Keep original v0.1 preflight and run a separate dlt contract test.

Verify with `make investigate`, AC-4 and the blocked-publication portion of AC-18.
Roll back by retaining the prior generation and disabling candidate promotion.

2026-12-20 local evidence in [acceptance](acceptance.md) and
[ADR-009](../../docs/adr/009-daily-publication.md). Reader handoff passed on Windows
and Ubuntu under WSL. Hosted CI and maintainer review of the mechanism remain pending.

## 3. Recover and prove parity (2–3 days)

- [x] T-40b (R-22) Quarantine, bounded retries, manual corrected replay, late records
  and freshness reporting. T-40a and T-40b together deliver T-40.
- [x] T-40c (R-14, R-22) Package the offline demo, CLI/Dagster parity tests, opt-in
  snapshot rehearsal and sanitized evidence for v0.3. Keep development cases out of
  the held-out benchmark.

Verify with `make recover`, `make reconcile`, `make check`, AC-18 and AC-25.
Roll back under the writer lock by restoring the previous verified generation, including
the matching registry and loader state. Reconcile again before resuming writes.

2026-12-22 local evidence in [acceptance](acceptance.md) and the [aggregate report](recovery-evidence.json). Hosted CI and release review are separate steps.
