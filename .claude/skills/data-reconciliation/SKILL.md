---
name: data-reconciliation
description: Use after a build to prove that the data is correct, not just well-formed: landing-vs-Bronze counts per batch, business totals against independently computed expected values, orphan foreign keys, grain duplicates, freshness and batch coverage. Also defines how acceptance cases are written (every expected value needs its origin). These checks are the non-LLM baseline the Quality agent is measured against.
---

# Data reconciliation

`dbt-conventions` checks how models are written. This skill checks that they compute the right
thing. A model can pass every convention and every schema test and still be wrong.

## The five checks

| # | Check | Query shape | Fails when |
|---|---|---|---|
| R1 | Counts per batch: landing vs Bronze | rows per `_batch_id` in landing files vs `brz_*` | any unexplained difference |
| R2 | Business totals vs expected | `sum(price)` in `fct_order_items` for a period vs the expected value | difference above the declared tolerance |
| R3 | Effective referential integrity | `left join` fact → dimension, count unmatched keys | any orphan (relationship tests can be filtered or warn-only; this count cannot) |
| R4 | Grain holds | `group by <primary_key> having count(*) > 1` | any duplicate |
| R5 | Freshness and coverage | max event date per batch, missing batches between first and last | max date behind the replay date, or a missing day |

```sql
-- R3: orders whose customer does not exist
select count(*) as orphan_orders
from {{ ref('fct_orders') }} as f
left join {{ ref('dim_customer') }} as d on f.customer_key = d.customer_key
where d.customer_key is null;
```

R5 must look at batches (`_batch_id` and the simulator's replay log), not just `max(date)`: a
table can have a recent max date and still be missing a whole day in the middle.

## Expected values and their origin

An expected value is only evidence if it was **not computed by the model under test**. Every
acceptance case states where its number comes from:

```yaml
- id: AC-GMV-2017-11
  model: fct_order_items
  filter: purchased_at >= '2017-11-01' and purchased_at < '2017-12-01'
  metric: sum(price)
  expected: 0        # placeholder: filled by the independent script, never by hand from the model
  tolerance: 0.01    # absolute, in BRL
  origin: scripts/expected/gmv_by_month.py over the raw Olist CSVs (no dbt involved)
```

Valid origins, strongest first: the chaos manifest (ground truth we injected), an independent
computation over the raw files, a published reference, a dated human decision. A case without an
origin is invalid and is reported as such, not run.

## Verdict

R1 to R5 and acceptance cases are deterministic gates: a failure fails the run. When a case
fails, either the model is wrong (fix the model) or the expected value is wrong (fix it in its
own commit, with its new origin, so the change is visible in review). Never adjust an expected
value to match the output.

## Report

```
data-reconciliation: run 2017-11-24 (batch 2017-11-24)
  R1 Landing vs Bronze ........ PASS  orders 512/512, items 588/588
  R2 Totals vs expected ....... FAIL  AC-GMV-2017-11 expected 1,010,271.37, got 1,019,844.12 (+0.95%)
  R3 Orphans .................. PASS
  R4 Grain .................... FAIL  fct_order_items: 37 duplicated (order_id, order_item_id)
  R5 Freshness / coverage ..... PASS  last batch 2017-11-24, no gaps
RESULT: FAIL
```

## Role in the evals

R1–R5 plus dbt tests plus simple statistical checks (row-count and null-rate z-scores per batch)
are the **non-LLM baseline** for incident detection. The Quality agent must beat this baseline on
precision and recall against the chaos manifest, or the scoreboard says it does not.
