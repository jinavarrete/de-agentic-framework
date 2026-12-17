# v0.1 implementation plan

[Spec](spec.md) · [Acceptance](acceptance.md) · [Later tasks](../release-criteria.md)

Phase 0 is historical. Implementation started on 2026-12-17 under the approved scope.
All commands below the foundation describe targets to implement.

### Phase 0: Repository foundation
- Verify: `make check` green; pre-commit passes on all files; CI green on first push
- Rollback: `git revert` the phase's commits; nothing outside the repo is touched
- [x] T-1 Init repo, license, `.gitignore` with reference material, data and credentials (R-1): 0a1ec3c
- [x] T-2 uv project, ruff, mypy strict, pytest, Makefile, pre-commit, confidential-terms guard (R-1): 2d88052
- [x] T-3 CI quality job, actions pinned by SHA (R-9): c74b655
- [x] T-4 Claude Code permissions and hooks (guard on git bypass, format on edit): c74b655
- [x] T-5 CLAUDE.md (R-10)
- [x] T-6 ADR-001 and ADR-002 (R-10): 4ba88ff
- [x] T-7 Skills and subagents rewritten as generic, Olist-based playbooks: 0ba0930
- [x] T-8 README v1 (R-10): ecdf7f6 (stale: superseded by T-9b)
- [x] T-9 This spec, plan and acceptance: 273e316 (stale: superseded by T-9b)
- [x] T-9a ADR-003 to ADR-006 and the business case template (R-10): branch `docs/roadmap-business-layer`
- [x] T-9b Historical README v2, CLAUDE.md layout, previous scope and dependencies (R-10): branch `docs/roadmap-business-layer`

## 1. Inputs and contracts

- [x] T-10 Choose downloader with justification; implement `make data` with license verification (R-2)
- [x] T-11 DATA_LICENSE.md: license, attribution, non-commercial and share-alike implications (R-10)
- [x] T-25 dlt pipeline in `ingestion/`: one landing folder → `raw_olist`, schema contract of ADR-004, state under `data/`; snapshot mode loads the full dataset as one batch (R-11, R-6)
- [x] T-16 dbt project, `local` profile, dlt raw tables declared as sources (R-5) *(was: dispatched `read_landing` macro, replaced by ADR-004)*
- [x] T-12 Hand-written CSV fixtures with the Olist schema (invented values, generated under ignored paths)

Verified 2026-12-17. Authenticated and public Kaggle downloads matched by SHA-256
for all nine CSVs (AC-2). The loader passed the new-table, rename and type controls
(AC-11). Roll back by reverting the loader and restoring the prior isolated workspace.

## 2. Warehouse and reconciliation

- [x] T-17 Bronze models, idempotent per batch, plus the idempotency test (R-5, R-6)
- [x] T-18 Silver models with contracts and tests (R-5)
- [x] T-19 Gold star schema with contracts, tests, grain and PII meta (R-5); run `dbt-design-gate` per model
- [x] T-26 KPI fact with additive components; `dbt-design-gate` before SQL; independent KPI function over CSVs for reconciliation (R-13)
- [x] T-27 Update skill `dbt-conventions` (Bronze section, layer table) for Bronze reading dlt sources, in the same commit as the first Bronze model (R-7, ADR-004)
- [x] T-20 Rules C1–C8 over `manifest.json`, known-findings registry with strict xfail (R-7)
- [x] T-21 Pre-commit hook: `dbt parse` + architecture rules, no database needed (R-7)
- [x] T-38 Implement R-21 and hand-calculate multi-item and multi-review examples.

Verified 2026-12-17. Two full loads of the same snapshot, each followed by a build and
independent reconciliation, preserved counts in Raw and Bronze and matched all 10,689
daily groups after the timezone correction. See [results](../../docs/devlog/2026-12-17.md)
and [design](../../docs/warehouse-design.md). AC-5 to AC-7, AC-12 and AC-23 passed locally.
Reproduce with `make warehouse` and `make reconcile`. Roll back by restoring the previous
models and rebuilding a separate target from the same immutable inputs.

## 3. Orchestration and release

- [x] T-39 Implement shared batch functions, CLI, incremental loads and date-range backfills.
- [x] T-28 Add Dagster partitions, assets, schedule, concurrency limit and definitions tests.
- [x] T-22 Wire fixture and full demo commands with separate output paths and failure exits.
- [x] T-23 Configure fixture CI and trusted-only full runs. Hosted evidence pending (AC-8).
- [x] T-15 Time the fixture path on a clean workspace and record setup time separately.
- [x] T-24 Update quickstart, data attribution, measured timings and release walkthrough.

Local evidence: [runbook](../../docs/orchestration.md). Keep v0.1 in progress pending
hosted CI (AC-8) and independent README review (AC-9).

Verify with `make check`, `make demo`, `make demo-full` and AC-22. Roll back by reverting
entry points and workflow changes together. Keep source files untouched.
