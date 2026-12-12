{#- Plain trig so the same SQL runs on DuckDB and BigQuery (BigQuery has no RADIANS/DEGREES). -#}

{% macro to_rad(deg) -%}
  (({{ deg }}) * 0.017453292519943295)
{%- endmacro %}

{% macro to_deg(rad) -%}
  (({{ rad }}) * 57.29577951308232)
{%- endmacro %}

{#- Smallest angle between two compass directions, 0..180 degrees. -#}
{% macro angle_diff(a, b) -%}
  (case
      when abs(({{ a }}) - ({{ b }})) > 180 then 360 - abs(({{ a }}) - ({{ b }}))
      else abs(({{ a }}) - ({{ b }}))
  end)
{%- endmacro %}
