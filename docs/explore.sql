-- Open data/warehouse.duckdb read-only and execute one statement at a time.
-- 1. Catalog. Exclude dlt internals and its transient staging schema.
select
    case
        when table_schema = 'raw_olist' then '1 Raw'
        when starts_with(table_name, 'brz_') then '2 Bronze'
        when starts_with(table_name, 'slv_') then '3 Silver'
        when starts_with(table_name, 'dim_') then '4 Gold dimensions'
        when starts_with(table_name, 'fct_') then '5 Gold facts'
    end as layer,
    table_schema, table_name, table_type
from information_schema.tables
where table_schema = 'main'
   or (table_schema = 'raw_olist' and not starts_with(table_name, '_dlt'))
order by layer, table_name;

-- 2. A row represents a purchase day in one customer state.
describe main.fct_daily_state_kpis;

-- 3. Recompute the four metrics from additive components.
-- Remove the grouping column and GROUP BY for the national totals.
select
    customer_state,
    sum(order_count) as eligible_orders,
    sum(gmv) as gmv_brl,
    round(sum(gmv) / nullif(sum(order_count), 0), 2) as ticket_brl,
    round(100.0 * sum(late_delivered_orders) / nullif(sum(delivered_orders), 0), 2) as late_pct,
    round(sum(review_score_sum) / nullif(sum(review_count), 0), 2) as avg_review
from main.fct_daily_state_kpis
group by customer_state
order by gmv_brl desc;

-- 4. Where did a high-GMV day come from? First find the leading day/state.
select purchase_day, customer_state, gmv, order_count
from main.fct_daily_state_kpis
order by gmv desc, purchase_day, customer_state
limit 5;

-- 5. Reconstruct that day from orders and items. Aggregate items before joining.
with items as (
    select order_id, sum(price) as subtotal
    from main.fct_order_items
    group by order_id
)
select o.purchase_day, c.customer_state, sum(i.subtotal) as gmv, count(*) as order_count
from main.fct_orders o
join items i on o.order_id = i.order_id
join main.dim_customer c on o.customer_id = c.customer_id
where o.order_status not in ('canceled', 'unavailable')
  and o.purchase_day = date '2017-11-24'
  and c.customer_state = 'SP'
group by o.purchase_day, c.customer_state;

-- 6. Trace the order volume back to a delivery, without displaying customer identifiers.
select _batch_id, _source_file, _dlt_load_id, count(*) as orders
from main.brz_olist__orders
group by _batch_id, _source_file, _dlt_load_id
order by _batch_id;
