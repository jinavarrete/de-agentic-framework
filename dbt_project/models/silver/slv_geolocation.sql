select distinct
    geolocation_state
from {{ ref('brz_olist__geolocation') }}
