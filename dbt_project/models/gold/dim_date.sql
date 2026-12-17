select distinct
    cast(order_purchase_timestamp as date) as purchase_day,
    cast(extract(year from order_purchase_timestamp) as integer) as purchase_year,
    cast(extract(month from order_purchase_timestamp) as integer) as purchase_month
from {{ ref('slv_orders') }}
