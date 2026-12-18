# Local model design review · v0.1

[Warehouse architecture](architecture/olist-technical-v0.1.0.drawio.png) ·
[Gold dimensional model](architecture/olist-gold-v0.1.0.drawio.png)

The diagrams use icons from the official sites for
[Dagster](https://dagster.io/site-icons/icon-192.png), [dlt](https://dlthub.com/images/favicon.png),
[DuckDB](https://duckdb.org/images/favicon/apple-touch-icon.png), [dbt](https://www.getdbt.com/img/site-meta/apple-touch-icon.png),
[Python](https://www.python.org/static/apple-touch-icon-144x144-precomposed.png) and [GitHub](https://github.githubassets.com/favicons/favicon.png).
The artwork is embedded in the editable draw.io source for offline viewing.

Decision before SQL: pass with a volume note. Batch replacement belongs in dlt. Bronze views
preserve one source row including duplicates and load identity without a second copy.
Silver projects typed business attributes and collapses identical records. Conflicting keys
fail tests instead of selecting an arbitrary winner. Raw free text stays below Silver.

| Source | Silver grain | Gold consumer |
|---|---|---|
| orders | order ID | fct_orders, dim_date (observed purchase dates) |
| order_items | order ID + item number | fct_order_items |
| order_payments | order ID + payment sequence | fct_payments |
| order_reviews | order ID + review ID | fct_reviews |
| customers | order-specific customer ID | dim_customer, dim_geography |
| sellers | seller ID | dim_seller |
| products | product ID | dim_product |
| product_category_name_translation | Portuguese category | optional lookup for dim_product |
| geolocation | state | dim_geography (customer states with optional geographic coverage) |

Gold facts retain orders without items. Child facts use order ID as a degenerate key
checked against fct_orders. Product, seller, customer, date and state lookups are unique
on their join keys. Aggregate items and reviews independently to order before computing
one additive row per purchase day and state. Compute ratios on read, never sum ratios.

Local snapshots are small enough for rebuilt Silver and Gold tables. The million-row
geolocation input is reduced to state coverage. Revisit materialization for daily partitions
and scale tests. All layer edges follow the dbt conventions.
