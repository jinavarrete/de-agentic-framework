select
    seller_id,
    seller_state
from {{ ref('slv_sellers') }}
