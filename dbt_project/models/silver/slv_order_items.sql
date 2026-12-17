select distinct
    order_id,
    cast(order_item_id as integer) as order_item_id,
    product_id,
    seller_id,
    cast(price as decimal(18,2)) as price,
    cast(freight_value as decimal(18,2)) as freight_value
from {{ ref('brz_olist__order_items') }}
