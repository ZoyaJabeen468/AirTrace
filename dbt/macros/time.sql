{#- Pakistan Standard Time is UTC+5 all year (no daylight saving), so a fixed offset is exact.
    Daily numbers use the local day, which is what people in Pakistan experience. -#}

{% macro add_hours(ts, n) -%}
  {{ return(adapter.dispatch('add_hours', 'airtrace')(ts, n)) }}
{%- endmacro %}

{% macro default__add_hours(ts, n) -%}
  ({{ ts }} + to_hours({{ n }}))
{%- endmacro %}

{% macro bigquery__add_hours(ts, n) -%}
  timestamp_add({{ ts }}, interval {{ n }} hour)
{%- endmacro %}

{% macro local_ts(ts) -%}
  {{ add_hours(ts, 5) }}
{%- endmacro %}

{#- First day of the (UTC) month, as a DATE. -#}
{% macro month_start(ts) -%}
  {{ return(adapter.dispatch('month_start', 'airtrace')(ts)) }}
{%- endmacro %}

{% macro default__month_start(ts) -%}
  cast(date_trunc('month', {{ ts }}) as date)
{%- endmacro %}

{% macro bigquery__month_start(ts) -%}
  date_trunc(date({{ ts }}), month)
{%- endmacro %}

{% macro local_date(ts) -%}
  cast({{ local_ts(ts) }} as date)
{%- endmacro %}

{% macro local_hour(ts) -%}
  extract(hour from {{ local_ts(ts) }})
{%- endmacro %}

{#- A DATE shifted by n days, still a DATE on both engines. -#}
{% macro add_days(d, n) -%}
  {{ return(adapter.dispatch('add_days', 'airtrace')(d, n)) }}
{%- endmacro %}

{% macro default__add_days(d, n) -%}
  cast({{ d }} + to_days(cast({{ n }} as integer)) as date)
{%- endmacro %}

{% macro bigquery__add_days(d, n) -%}
  date_add({{ d }}, interval {{ n }} day)
{%- endmacro %}
