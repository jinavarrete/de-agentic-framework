---
name: dimensional-modeling
description: Use when designing or reviewing the Gold layer as a whole (which facts and dimensions exist, the grain of each fact, conformed dimensions) or when checking that a data model really answers the business questions. Grain-first method with fact archetypes and anti-patterns, illustrated with Olist. Not for a single model during development (use dbt-design-gate) nor for SQL patterns (use dbt-conventions).
---

# Dimensional modeling, grain first

**A wrong grain is the most common root cause of wrong metrics.** The design is not done until
every fact has a one-sentence grain a business user would confirm: *"one row = one item of one
order"*. If the sentence needs an "and", it describes two facts.

## Method

### 1. Decompose every business question

```
question  →  metric  →  grain of the fact  →  dimensions (the "by ...")
```

*"What is the late-delivery rate by customer state and month?"*
- metric: late delivered orders / delivered orders (store both counts, never the rate)
- grain: one row per order (delivery dates live on the order)
- dimensions: customer geography, purchase date (month)

The "by X", "per Y", "for each Z" in the question are the dimensions; the quantity is the
metric. A question nobody can phrase this way is not ready to model.

### 2. Pick the fact archetype

| Archetype | One row is | Olist example |
|---|---|---|
| Transaction | an event | `fct_order_items`: one item of one order |
| Periodic snapshot | the state at a cut-off | daily open-orders backlog per seller |
| Accumulating snapshot | a process whose milestones fill in over time | `fct_orders`: purchased → approved → handed to carrier → delivered → reviewed |

Additivity follows the archetype: transaction measures sum everywhere; snapshot balances do not
sum over time; ratios never sum, so keep numerator and denominator.

### 3. Conform the dimensions

One shared dimension per business entity: `dim_customer`, `dim_seller`, `dim_product`,
`dim_date`, `dim_geography`. Geography plays two roles (customer and seller location); date plays
several (purchase, approval, delivery). Never build one customer dimension per fact.

### 4. Trace the Medallion path and record decisions

For every Gold model, write its chain landing → Bronze → Silver → Gold and every modeling decision
with the alternative that was rejected (history or not, how late-arriving data is handled, where
a business rule lives). Anything that needs a business answer is an open question, not a guess.

## Olist traps (verify, do not assume)

- **`customer_id` is per order**, not per person: the person is `customer_unique_id`. A customer
  dimension keyed on `customer_id` counts every repeat purchase as a new customer.
- **Orders can contain items from several sellers.** A seller-level late-delivery rate cannot be
  computed at order grain without an allocation rule: use item grain or state the rule.
- **Payments are many per order** (installments, vouchers). Joining payments to items multiplies
  both; aggregate each to the order before combining.
- **Geolocation has many rows per zip prefix.** Aggregate to one point per prefix before joining,
  or every customer row fans out.
- **Review ids are not guaranteed unique.** Test uniqueness before declaring a primary key.

## Anti-patterns

| Anti-pattern | Symptom | Fix |
|---|---|---|
| Ambiguous grain | the grain sentence has an "and"; the PK cannot be named | split into two models |
| Fact-to-fact join | a Gold model joins two facts of different grain (items × payments) | aggregate both to a common grain first, or keep them separate and relate through conformed dimensions |
| Stored ratio | a `late_delivery_rate` column in Gold | store numerator and denominator; compute the ratio in the semantic layer |
| Dimension per fact | `dim_customer_orders` and `dim_customer_reviews` | one conformed `dim_customer` |
| Orphan Gold model | answers no question in any spec | remove it or write down the question |

## Done when

- [ ] Every business question in the spec maps to at least one Gold model.
- [ ] Every fact has a one-sentence grain and a named primary key (simple or composite).
- [ ] Dimensions are conformed and shared.
- [ ] Every metric has its additivity resolved.
- [ ] Every Gold model has a complete Bronze → Silver → Gold path, without skipping layers.
