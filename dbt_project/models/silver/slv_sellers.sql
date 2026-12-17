select distinct
    seller_id,
    seller_state
from {{ ref('brz_olist__sellers') }}
