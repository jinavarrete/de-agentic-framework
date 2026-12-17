# ADR-007 · Parquet for local load packages

Proposed · 2026-12-17

The full Olist snapshot includes over one million geolocation rows. On Windows the initial
SQL VALUES load reached roughly 6 GB of resident memory. Limiting statements to 2,000 rows
helped concurrent loading but still required parsing every value in SQL.

Use the dlt parquet extra (PyArrow) for intermediate load packages. DuckDB can read the
columnar files directly. CSV remains the source and the dlt contracts, audit fields and
merge keys from ADR-004 still apply. This adds a native wheel to local and CI installations.
Keep packages under the ignored data directory. Validate decimal sums and repeated loads
against independent CSV counts. Fall back to bounded INSERT statements if unavailable
by reverting the loader and dependency change together.
