# ADR-008 · Single local writer per warehouse

Proposed · 2026-12-17

Concurrent Dagster and direct Python runs can otherwise interleave extraction, dbt rebuilds
and reconciliation even if DuckDB serializes individual write connections. Use filelock as
a direct dependency to hold a cross-platform OS lock for the full in-process cycle. Acquire
it once per target directory and fail immediately on contention. The lock file may remain
after a successful run. Its presence alone does not indicate an active lock.

A Dagster concurrency limit alone cannot protect CLI runs. The local lock only coordinates
callers using this pipeline on a shared local filesystem. Review distributed coordination
before introducing multiple executors or remote targets.
