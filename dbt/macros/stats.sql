{#- Median as a window function and as an aggregate. BigQuery has no MEDIAN, so it uses
    PERCENTILE_CONT (window) and APPROX_QUANTILES (aggregate). The median is "robust":
    one broken sensor reading 999 can't drag it far, unlike the mean. -#}

{% macro median_over(expr, partition_by) -%}
  {{ return(adapter.dispatch('median_over', 'airtrace')(expr, partition_by)) }}
{%- endmacro %}

{% macro default__median_over(expr, partition_by) -%}
  median({{ expr }}) over (partition by {{ partition_by }})
{%- endmacro %}

{% macro bigquery__median_over(expr, partition_by) -%}
  percentile_cont({{ expr }}, 0.5) over (partition by {{ partition_by }})
{%- endmacro %}

{% macro median_agg(expr) -%}
  {{ return(adapter.dispatch('median_agg', 'airtrace')(expr)) }}
{%- endmacro %}

{% macro default__median_agg(expr) -%}
  median({{ expr }})
{%- endmacro %}

{% macro bigquery__median_agg(expr) -%}
  approx_quantiles({{ expr }}, 2)[offset(1)]
{%- endmacro %}
