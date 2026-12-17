select
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp,
    order_approved_at,
    order_delivered_carrier_date,
    order_delivered_customer_date,
    order_estimated_delivery_date,
    _batch_id,
    _source_file,
    _loaded_at,
    _dlt_load_id
from {{ source('raw_olist', 'orders') }}
