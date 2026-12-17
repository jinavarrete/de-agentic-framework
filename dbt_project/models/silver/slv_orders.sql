select distinct
    order_id,
    customer_id,
    order_status,
    cast(order_purchase_timestamp as timestamp) as order_purchase_timestamp,
    cast(order_delivered_customer_date as date) as order_delivered_customer_date,
    cast(order_estimated_delivery_date as date) as order_estimated_delivery_date
from {{ ref('brz_olist__orders') }}
