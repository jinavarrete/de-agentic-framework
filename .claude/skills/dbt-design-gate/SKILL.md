---
name: dbt-design-gate
description: Use right before writing the SQL of a new or substantially changed dbt model, or when someone describes a join between facts. Checks five design properties (stateable grain, grain compatibility/fan-out, layer flow, materialization vs volume, metric additivity) and returns PASS / PASS WITH NOTES / FAIL. Not for reviewing written code (dbt-conventions) or loaded data (data-reconciliation).
---

# dbt design gate

The conventions checks and the data checks look at what was already built. This gate runs
**before the SQL exists**, when fixing a design costs minutes instead of a rebuild of everything
downstream. The errors it catches pass every other check: a Gold model with the wrong grain has
perfect naming, green tests, and totals that "reconcile" against a Silver model that was already
duplicated.

The Builder agent runs this gate before generating any model; a FAIL stops generation.

## Inputs

1. Model name and layer.
2. The models it will `ref()` (and their grain).
3. Its grain: what one row means. **If it cannot be said in one sentence, that is the finding.**
4. Approximate row count of its inputs.

Read the spec's design notes first; ask only for what is missing and material.

## Checks

| # | Check | Fail when | Severity |
|---|---|---|---|
| D1 | Grain is stateable | no one-sentence grain, the sentence contains "and", or the PK cannot be named | blocking |
| D2 | Grains are compatible | a join can match more than one row on either side without that being the intent (fact × fact, fact × non-unique lookup) | blocking |
| D3 | Layer flow is respected | Gold reads Bronze, Silver reads Gold, Bronze reads any `ref()`, or there is a cycle | blocking |
| D4 | Materialization fits the volume | full rebuild of a large, append-mostly table; `incremental` on a small one | note |
| D5 | Metrics are additive where they will be aggregated | a ratio, average or percentage stored as a column to be summed | blocking if it will be summed, note otherwise |

Layer flow reference: Bronze reads sources only; Silver reads Bronze or Silver; Gold reads Silver
or Gold (Gold → Gold only for aggregates of another Gold model, documented).

## Olist example

Proposed: `fct_seller_performance`, "one row per seller and month, with GMV, late-delivery rate
and average review score", built by joining `slv_order_items` to `slv_order_payments` and
`slv_order_reviews`.

```
dbt design gate: fct_seller_performance
Grain: "one row = one seller per month"
Reads: slv_order_items, slv_order_payments, slv_order_reviews

  D1 Grain stateable ............ PASS
  D2 Grain compatible ........... FAIL  items × payments fans out (many payments per order, many items per order)
  D3 Layer flow ................. PASS
  D4 Materialization ............ PASS  ~3k sellers × 25 months as table
  D5 Additivity ................. FAIL  late_delivery_rate and avg_review_score stored as values to be averaged

RESULT: FAIL. Fix the blocking findings before writing SQL.
  D2 → aggregate items and payments to order grain separately, then roll up to seller-month
  D5 → store late_orders, delivered_orders, review_score_sum, review_count; compute ratios in the semantic layer
```

PASS WITH NOTES lets you continue, with the note recorded in the spec's design notes.

## How it relates to the other checks

| Check | When | Validates |
|---|---|---|
| `dbt-design-gate` | before writing SQL | grain, fan-out, layer flow, materialization, additivity |
| `dbt-conventions` | before the commit / PR | naming, audit columns, contracts, tests, docs, PII tags |
| `data-reconciliation` | after the build | counts, totals, orphans, duplicates, freshness |

For the whole-model design (which facts and dimensions exist at all), use `dimensional-modeling`.
