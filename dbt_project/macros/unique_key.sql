{% test unique_key(model, keys) %}
select {{ keys | join(', ') }}
from {{ model }}
group by {{ keys | join(', ') }}
having count(*) > 1
{% endtest %}
