select
    order_id,
    review_id,
    review_score
from {{ ref('slv_order_reviews') }}
