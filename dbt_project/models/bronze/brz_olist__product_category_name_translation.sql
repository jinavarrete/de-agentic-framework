select
    product_category_name,
    product_category_name_english,
    _batch_id,
    _source_file,
    _loaded_at,
    _dlt_load_id
from {{ source('raw_olist', 'product_category_name_translation') }}
