{#- Pakistan Standard Time is UTC+5 all year (no daylight saving), so a fixed offset is exact.
    Daily numbers use the local day, which is what people in Pakistan experience. -#}

{% macro local_ts(ts) -%}
  {{ return(adapter.dispatch('local_ts', 'airtrace')(ts)) }}
{%- endmacro %}

{% macro default__local_ts(ts) -%}
  ({{ ts }} + interval 5 hour)
{%- endmacro %}

{% macro bigquery__local_ts(ts) -%}
  timestamp_add({{ ts }}, interval 5 hour)
{%- endmacro %}

{% macro local_date(ts) -%}
  cast({{ local_ts(ts) }} as date)
{%- endmacro %}

{% macro local_hour(ts) -%}
  extract(hour from {{ local_ts(ts) }})
{%- endmacro %}
