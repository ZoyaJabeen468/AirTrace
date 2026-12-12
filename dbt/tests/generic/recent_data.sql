{#- Fails if the newest value in `column_name` is older than `max_age_days`.
    This catches pipelines that "succeed" while collecting nothing. -#}
{% test recent_data(model, column_name, max_age_days) %}
select newest
from (select max({{ column_name }}) as newest from {{ model }}) as m
where newest is null
    or {{ dbt.datediff('newest', dbt.current_timestamp(), 'day') }} > {{ max_age_days }}
{% endtest %}
