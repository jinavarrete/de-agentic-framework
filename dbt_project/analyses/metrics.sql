-- Roll up additive components first. Undefined rates remain null.
select
    sum(gmv) as gmv,
    sum(gmv) / nullif(sum(order_count), 0) as average_ticket,
    100.0 * sum(late_delivered_orders) / nullif(sum(delivered_orders), 0) as late_delivery_pct,
    sum(review_score_sum) / nullif(sum(review_count), 0) as average_review_score
from {{ ref('fct_daily_state_kpis') }}
