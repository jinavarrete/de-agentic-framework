select p.product_id, p.product_category_name, t.product_category_name_english
from {{ ref('slv_products') }} as p
left join {{ ref('slv_product_category_name_translation') }} as t
    on p.product_category_name = t.product_category_name
