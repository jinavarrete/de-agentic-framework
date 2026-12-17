select distinct
    order_id,
    review_id,
    cast(review_score as integer) as review_score
from {{ ref('brz_olist__order_reviews') }}
