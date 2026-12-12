{#- Fails if fewer than `min_rows` rows match `condition`, e.g. "at least 4 reference
    monitors". This catches a column that silently turns empty after an upstream change. -#}
{% test min_rows_where(model, condition, min_rows) %}
select matching
from (select count(*) as matching from {{ model }} where {{ condition }}) as m
where matching < {{ min_rows }}
{% endtest %}
