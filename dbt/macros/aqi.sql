{#- US EPA PM2.5 categories (24-hour average, breakpoints revised Feb 2024). -#}
{% macro pm25_category(col) -%}
  case
    when {{ col }} is null then null
    when {{ col }} <= 9.0 then 'Good'
    when {{ col }} <= 35.4 then 'Moderate'
    when {{ col }} <= 55.4 then 'Unhealthy for sensitive groups'
    when {{ col }} <= 125.4 then 'Unhealthy'
    when {{ col }} <= 225.4 then 'Very unhealthy'
    else 'Hazardous'
  end
{%- endmacro %}
