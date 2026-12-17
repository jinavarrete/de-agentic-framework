select
    order_id,
    order_item_id,
    product_id,
    seller_id,
    shipping_limit_date,
    price,
    freight_value,
    _batch_id,
    _source_file,
    _loaded_at,
    _dlt_load_id
from {{ source('raw_olist', 'order_items') }}
