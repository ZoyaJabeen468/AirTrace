-- Module 7 FE-3 / FE-4: forecast accuracy by model, city, season and horizon.
--   mae   mean absolute error (µg/m³): the typical miss
--   rmse  root mean squared error: punishes big misses more (a 100 µg/m³ miss on a smog
--         day matters more than ten 10 µg/m³ misses)
--   bias  mean error: positive = forecasts too high
--   skill_vs_persistence_pct  100 x (1 - MAE / persistence MAE on the SAME rows):
--         0 = no better than "tomorrow = today", negative = worse
-- city_code 'ALL' and season 'All year' are the totals.
with rows_ as (
    select forecast_set, model, city_code, season, lead_day, error, abs_error,
        abs(persistence_pm25 - observed_pm25) as persistence_abs_error
    from {{ ref('fct_forecast_scorecard_daily') }}
),

expanded as (
    select forecast_set, model, city_code, season, lead_day, error, abs_error, persistence_abs_error
    from rows_
    union all
    select forecast_set, model, 'ALL', season, lead_day, error, abs_error, persistence_abs_error
    from rows_
    union all
    select forecast_set, model, city_code, 'All year', lead_day, error, abs_error, persistence_abs_error
    from rows_
    union all
    select forecast_set, model, 'ALL', 'All year', lead_day, error, abs_error, persistence_abs_error
    from rows_
)

select
    forecast_set,
    model,
    city_code,
    season,
    lead_day,
    cast(count(*) as {{ dbt.type_int() }}) as forecasts,
    round(avg(abs_error), 1) as mae,
    round(sqrt(avg(error * error)), 1) as rmse,
    round(avg(error), 1) as bias,
    round(avg(persistence_abs_error), 1) as persistence_mae,
    round(100 * (1 - avg(abs_error) / nullif(avg(persistence_abs_error), 0)), 1)
        as skill_vs_persistence_pct
from expanded
group by 1, 2, 3, 4, 5
