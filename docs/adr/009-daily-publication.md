# ADR-009: Publish daily warehouses by generation

- **Status:** Proposed mechanism under approved v0.2 isolation requirements
- **Date:** 2026-12-20
- **Deciders:** Maintainer approved isolation, early detection and evidence separation

## Context

The v0.1 [daily job](../../orchestration/pipeline.py) wrote before reconciliation.
A writer lock prevents overlapping writers but direct readers can still see invalid data.
Windows can refuse replacement of a database while readers hold it open.

## Decision

We will acquire the workspace lock before resolving CURRENT. Copy the verified
DuckDB file, dlt state and batch registry into a fresh generation. Freeze the nine
incoming files and register their absolute paths there. Historical paths refer to
retained immutable inputs. Close connections and verify before atomically replacing
a small CURRENT file on the same local filesystem. Readers resolve it once per session.
Reject stale promotion. Only complete daily jobs can publish. Snapshot demos stay separate.

## Consequences

Old readers can finish. New readers see the last successful publication or explicit
unavailability. Interrupted staging leaves unreferenced files. Keep generations private
and retain ancestors while their inputs are referenced. Space grows with each attempt.
Rebuild v0.1 daily workspaces from clean partitions in order, without promoting the old
file implicitly. Do not relocate a workspace with absolute registry entries.
This protects against process interruption, not host disk loss or malicious local users.
No new runtime dependencies. The [publication tests](../../tests/test_publication.py)
passed on Windows and Ubuntu under WSL using a Linux temporary directory. They cover
an open DuckDB reader, a stale writer and interruption before pointer replacement.
Hosted Linux CI remains a separate check.

## Alternatives considered

In-place rollback cannot cover independent dlt and dbt commits. Swapping only the
database breaks registry consistency and can fail under active readers. Rebuilding all
historical inputs on every day increases processing cost.
