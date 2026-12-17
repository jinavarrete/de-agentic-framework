-- Reduce both child grains before joining so reviews cannot multiply revenue.
with items as (
    select order_id, sum(price) as amount
    from {{ ref('fct_order_items') }}
    group by order_id
),
reviews as (
    select order_id, sum(review_score) as scores, count(review_score) as scored
    from {{ ref('fct_reviews') }}
    group by order_id
),
eligible as (
    select
        o.purchase_day, c.customer_state, i.amount, r.scores, r.scored,
        case when o.order_status = 'delivered'
            and o.order_delivered_customer_date is not null
            and o.order_estimated_delivery_date is not null then 1 else 0 end as delivered,
        case when o.order_status = 'delivered'
            and o.order_delivered_customer_date > o.order_estimated_delivery_date
            then 1 else 0 end as late
    from {{ ref('fct_orders') }} as o
    inner join items as i on o.order_id = i.order_id
    inner join {{ ref('dim_customer') }} as c on o.customer_id = c.customer_id
    left join reviews as r on o.order_id = r.order_id
    where o.order_status not in ('canceled', 'unavailable')
)
select
    purchase_day, customer_state,
    cast(sum(amount) as decimal(18,2)) as gmv,
    count(*) as order_count,
    cast(sum(delivered) as bigint) as delivered_orders,
    cast(sum(late) as bigint) as late_delivered_orders,
    cast(coalesce(sum(scores), 0) as bigint) as review_score_sum,
    cast(coalesce(sum(scored), 0) as bigint) as review_count
from eligible
group by purchase_day, customer_state
