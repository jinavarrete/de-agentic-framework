select distinct
    customer_id,
    customer_unique_id,
    customer_state
from {{ ref('brz_olist__customers') }}
