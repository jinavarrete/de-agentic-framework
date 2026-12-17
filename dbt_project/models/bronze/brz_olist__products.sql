select
    product_id,
    product_category_name,
    product_name_lenght,
    product_description_lenght,
    product_photos_qty,
    product_weight_g,
    product_length_cm,
    product_height_cm,
    product_width_cm,
    _batch_id,
    _source_file,
    _loaded_at,
    _dlt_load_id
from {{ source('raw_olist', 'products') }}
