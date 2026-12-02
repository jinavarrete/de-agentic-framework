# v0.1 Foundation: plan

Spec: [spec.md](spec.md). Acceptance: [acceptance.md](acceptance.md).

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
- [x] T-8 README v1 (R-10)
- [x] T-9 This spec, plan and acceptance

### Phase 1: Data acquisition
- Verify: `make data` on a clean machine downloads the nine tables and exits 0; license check
  fails on a mocked license change
- Rollback: `rm -rf data/raw`; revert the commit
- [ ] T-10 Choose downloader with justification; implement `make data` with license verification (R-2)
- [ ] T-11 DATA_LICENSE.md: license, attribution, non-commercial and share-alike implications (R-10)

### Phase 2: Simulator
- Verify: `uv run pytest tests/simulator` green, including byte-identical output for a fixed seed
- Rollback: revert; `rm -rf data/landing`
- [ ] T-12 Hand-written CSV fixtures with the Olist schema (design note *Test data*)
- [ ] T-13 Day-by-day replay into landing with start date, days and seed (R-3)
- [ ] T-14 Chaos scenarios and `chaos_manifest.json` (R-4)
- [ ] T-15 Measure and set the `make demo` window (open question)

### Phase 3: dbt lakehouse on DuckDB
- Verify: `dbt build` on fixtures and on real data, zero errors on a clean replay
- Rollback: revert; delete the DuckDB file (everything rebuilds from landing)
- [ ] T-16 dbt project, `local` profile, dispatched `read_landing` macro (R-5)
- [ ] T-17 Bronze models, idempotent per batch, plus the idempotency test (R-5, R-6)
- [ ] T-18 Silver models with contracts and tests (R-5)
- [ ] T-19 Gold star schema with contracts, tests, grain and PII meta (R-5); run `dbt-design-gate` per model

### Phase 4: Architecture rules
- Verify: `uv run pytest tests/architecture` green; the negative test proves a violation fails
- Rollback: revert
- [ ] T-20 Rules C1–C8 over `manifest.json`, known-findings registry with strict xfail (R-7)
- [ ] T-21 Pre-commit hook: `dbt parse` + architecture rules, no database needed (R-7)

### Phase 5: Demo and CI
- Verify: `make demo` from a fresh clone under five minutes (timed); CI dbt job green with the secret
- Rollback: revert
- [ ] T-22 `make demo` with the detection report per injected scenario (R-8)
- [ ] T-23 CI job `dbt build` on real Olist, cached by dataset version, skipped without secret (R-9)
- [ ] T-24 README quickstart updated with the real commands and timings
