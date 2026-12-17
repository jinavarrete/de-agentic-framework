select
    geolocation_zip_code_prefix,
    geolocation_lat,
    geolocation_lng,
    geolocation_city,
    geolocation_state,
    _batch_id,
    _source_file,
    _loaded_at,
    _dlt_load_id
from {{ source('raw_olist', 'geolocation') }}
