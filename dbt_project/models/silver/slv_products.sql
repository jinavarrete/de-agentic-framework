select distinct
    product_id,
    product_category_name
from {{ ref('brz_olist__products') }}
