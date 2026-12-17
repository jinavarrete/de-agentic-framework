# v0.1 implementation plan

[Spec](spec.md) · [Acceptance](acceptance.md) · [Later tasks](../release-criteria.md)

Phase 0 is historical. Remaining tasks are proposed under the revised scope.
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

- [ ] T-10 Choose downloader with justification; implement `make data` with license verification (R-2)
- [ ] T-11 DATA_LICENSE.md: license, attribution, non-commercial and share-alike implications (R-10)
- [ ] T-25 dlt pipeline in `ingestion/`: one landing folder → `raw_olist`, schema contract of ADR-004, state under `data/`; snapshot mode loads the full dataset as one batch (R-11, R-6)
- [ ] T-16 dbt project, `local` profile, dlt raw tables declared as sources (R-5) *(was: dispatched `read_landing` macro, replaced by ADR-004)*
- [ ] T-12 Hand-written CSV fixtures with the Olist schema (invented values, generated under ignored paths)

Verify with `make data` and ingestion tests (AC-2, AC-11). Roll back by reverting the
loader change and switching back to the previous isolated state directory.

## 2. Warehouse and reconciliation

- [ ] T-17 Bronze models, idempotent per batch, plus the idempotency test (R-5, R-6)
- [ ] T-18 Silver models with contracts and tests (R-5)
- [ ] T-19 Gold star schema with contracts, tests, grain and PII meta (R-5); run `dbt-design-gate` per model
- [ ] T-26 KPI fact with additive components; `dbt-design-gate` before SQL; independent KPI function over CSVs for reconciliation (R-13)
- [ ] T-27 Update skill `dbt-conventions` (Bronze section, layer table) for Bronze reading dlt sources, in the same commit as the first Bronze model (R-7, ADR-004)
- [ ] T-20 Rules C1–C8 over `manifest.json`, known-findings registry with strict xfail (R-7)
- [ ] T-21 Pre-commit hook: `dbt parse` + architecture rules, no database needed (R-7)
- [ ] T-38 Implement R-21 and hand-calculate multi-item and multi-review examples.

Verify with `uv run dbt build --project-dir dbt_project` and architecture and reconciliation
tests (AC-5–7, AC-12, AC-23). Roll back by restoring the prior models and rebuilding a
separate local target from the same immutable inputs.

## 3. Orchestration and release

- [ ] T-39 Implement shared batch functions, CLI, incremental loads and date-range backfills.
- [ ] T-28 Add Dagster partitions, assets, schedule, concurrency limit and definitions tests.
- [ ] T-22 Wire fixture and full demo commands with separate output paths and failure exits.
- [ ] T-23 Run the fixture build in CI and gate the real-data job on trusted secrets.
- [ ] T-15 Time the fixture path on a clean workspace and record setup time separately.
- [ ] T-24 Update quickstart, data attribution, measured timings and release walkthrough.

Verify with `make check`, `make demo`, `make demo-full` and AC-22. Roll back by reverting
entry points and workflow changes together. Keep source files untouched.
