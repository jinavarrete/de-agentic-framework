-- Reject missing sellers before Silver joins can hide an invalid item.
select 1 as missing_seller
from {{ ref('brz_olist__order_items') }}
where seller_id is null
