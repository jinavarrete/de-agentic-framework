---
name: dbt-conventions
description: Single source of truth for how dbt models are written in this repo (layers, naming, audit columns, idempotent incremental loads, contracts, YAML, PII tags, DuckDB/Databricks differences) plus the pre-commit checklist. Use when generating, changing or reviewing anything under dbt_project/models, and before committing it. The Builder agent generates models from these patterns.
---

# dbt conventions

Patterns and the checklist live here once; commands, agents and tests reference this file
instead of copying it. Most checklist items are also enforced deterministically by
`tests/architecture/` over dbt's `manifest.json`; this skill is the human-readable contract.

## Layers and naming

| Layer | Folder | Model name | Reads | Purpose |
|---|---|---|---|---|
| Bronze | `models/bronze/` | `brz_<source>__<entity>` | landing files only | raw rows + audit columns, append per batch |
| Silver | `models/silver/` | `slv_<entity>` | Bronze, Silver | typed, deduplicated, conformed; contracts enforced |
| Gold | `models/gold/` | `fct_<process>`, `dim_<entity>` | Silver, Gold | star schema for consumption; contracts enforced |

Lowercase snake_case, English identifiers, one model = one responsibility. Example chain:
`brz_olist__orders` → `slv_orders` → `fct_orders`.

## Bronze: raw plus audit, idempotent per batch

Landing files are read through one dispatched macro, so the model is identical on both targets
(pattern sketch; the real macros live in `dbt_project/macros/`):

```sql
-- models/bronze/brz_olist__orders.sql
-- Raw orders as delivered by the simulator; one landing folder per business day (= batch).
{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key='_batch_id'
) }}

with landing as (
    -- read_landing exposes _source_file; the batch id is the day folder in that path
    select *, {{ batch_id_from_path('_source_file') }} as _batch_id
    from {{ read_landing('orders') }}
)

select *, current_timestamp as _loaded_at
from landing
{% if is_incremental() %}
where _batch_id not in (select _batch_id from {{ this }})
{%- if var('reload_batch', none) %}
   or _batch_id = '{{ var("reload_batch") }}'  -- explicit reprocessing of one day
{%- endif %}
{% endif %}
```

Audit columns are mandatory in the final select of every Bronze model: `_batch_id`,
`_source_file`, `_loaded_at`. Re-running a batch replaces it (delete+insert on `_batch_id`) and
never duplicates it. That is what "idempotent load" means here, and it is tested.

## Silver: one CTE per responsibility, explicit columns

```sql
-- models/silver/slv_orders.sql
with source as (
    select * from {{ ref('brz_olist__orders') }}
),

latest_per_order as (  -- the simulator can resend an order; keep its most recent version
    select *,
        row_number() over (partition by order_id order by _batch_id desc, _loaded_at desc) as _rn
    from source
),

typed as (
    select
        order_id,
        customer_id,
        order_status,
        cast(order_purchase_timestamp as timestamp)       as purchased_at,
        cast(order_delivered_customer_date as timestamp)  as delivered_at,
        cast(order_estimated_delivery_date as timestamp)  as estimated_delivery_at,
        _batch_id
    from latest_per_order
    where _rn = 1
)

select * from typed
```

`select *` is allowed only from a CTE whose columns are explicit (as above); the final shape must
be readable without running the model.

## Gold

Explicit columns, surrogate keys only when the natural key is not stable, metrics stored as
additive components (counts and sums, never ratios). See `dimensional-modeling` for grain rules.

## YAML: the minimum per model

```yaml
models:
  - name: fct_order_items
    description: One row per item of an order, with price and freight. Source of GMV.
    config:
      contract: {enforced: true}
      meta:
        grain: one row per order item
        primary_key: [order_id, order_item_id]
    data_tests:
      - dbt_utils.unique_combination_of_columns:
          combination_of_columns: [order_id, order_item_id]
    columns:
      - name: order_id
        data_type: varchar
        data_tests: [not_null]
      - name: seller_id
        data_type: varchar
        data_tests:
          - not_null
          - relationships: {to: ref('dim_seller'), field: seller_id}
      - name: customer_zip_code_prefix
        data_type: varchar
        meta: {pii: quasi_identifier}
```

PII classification lives in column `meta.pii`: `direct_identifier` (identifies a person on its
own) or `quasi_identifier` (identifies in combination: zip prefix, city, a stable customer key).
Columns without `meta.pii` are non-PII. Guardrails and the security reviewer read these tags.

## Engines

Write portable SQL; when a construct differs, put it behind a macro with `adapter.dispatch`
(`duckdb__read_landing`, `databricks__read_landing`). Model files never branch on `target.type`.

| Concern | DuckDB (local) | Databricks |
|---|---|---|
| Read landing files | `read_csv(..., filename=true)` | `read_files(...)` with `_metadata.file_path` |
| Idempotent batch load | `delete+insert` on `_batch_id` | `replace_where` / `insert_overwrite` on `_batch_id` |
| Table format | DuckDB native | Delta |

## Checklist before committing

| # | Rule | Enforced by |
|---|---|---|
| C1 | Name matches the layer pattern and folder | architecture test |
| C2 | Bronze has the three audit columns in its final select | architecture test |
| C3 | Layer flow respected (see table above) | architecture test |
| C4 | Every Silver/Gold model has a YAML entry with a description | architecture test |
| C5 | `meta.grain` and `meta.primary_key` declared; PK has uniqueness + not_null tests | architecture test |
| C6 | Every FK in a fact has a `relationships` test to its dimension | architecture test |
| C7 | Contract enforced on every Silver/Gold model | architecture test |
| C8 | PII-looking columns carry `meta.pii` | architecture test + security review |
| C9 | No hard-coded business literals (dates, ids, thresholds): use `var()` | review |
| C10 | CTE comments explain *why*, not *what* | review |

A failing C1–C8 blocks the commit. C9–C10 are review findings.
