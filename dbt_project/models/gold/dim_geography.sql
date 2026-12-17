select distinct c.customer_state, g.geolocation_state
from {{ ref('slv_customers') }} as c
left join {{ ref('slv_geolocation') }} as g on c.customer_state = g.geolocation_state
