select
    seller_id,
    seller_zip_code_prefix,
    seller_city,
    seller_state,
    _batch_id,
    _source_file,
    _loaded_at,
    _dlt_load_id
from {{ source('raw_olist', 'sellers') }}
