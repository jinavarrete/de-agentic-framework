select distinct
    product_category_name,
    product_category_name_english
from {{ ref('brz_olist__product_category_name_translation') }}
