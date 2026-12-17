select
    order_id, customer_id, order_status,
    cast(order_purchase_timestamp as date) as purchase_day,
    order_delivered_customer_date, order_estimated_delivery_date
from {{ ref('slv_orders') }}
