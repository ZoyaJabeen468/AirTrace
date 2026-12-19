-- Module 7 FE-3: every daily forecast next to what was actually observed.
--
--   forecast_set  backtest = walk-forward test of our models on past months
--                 live     = forecasts stored when they were made (ours and CAMS)
--   model         combined (LightGBM + LSTM average), lightgbm, lstm, cams, persistence
-- Persistence ("tomorrow = today") is added for exactly the same city/day/lead rows as the
-- other forecasts, so every model is compared with the baseline on equal terms.
with truth as (
    select city_code, local_date, truth_pm25
    from {{ ref('int_city_truth_daily') }}
),

backtest as (
    select
        'backtest' as forecast_set,
        model,
        city_code,
        cast(issue_date as date) as issue_date,
        cast(target_date as date) as target_date,
        cast(lead_day as {{ dbt.type_int() }}) as lead_day,
        predicted_pm25
    from {{ source('forecast', 'forecast_backtest') }}
),

issued_ranked as (
    select
        *,
        -- two pipeline runs a day can issue from the same day: keep the latest
        row_number() over (
            partition by model, city_code, issue_date, lead_day order by issued_at_utc desc
        ) as rn
    from {{ source('forecast', 'forecast_issued') }}
),

live as (
    select
        'live' as forecast_set,
        model,
        city_code,
        cast(issue_date as date) as issue_date,
        cast(target_date as date) as target_date,
        cast(lead_day as {{ dbt.type_int() }}) as lead_day,
        predicted_pm25
    from issued_ranked
    where rn = 1
    union all
    select
        'live' as forecast_set,
        'cams' as model,
        city_code,
        issue_date,
        target_date,
        lead_day,
        predicted_pm25
    from {{ ref('int_cams_forecast_daily') }}
),

models as (
    select * from backtest
    union all
    select * from live
),

with_persistence as (
    select * from models
    union all
    select distinct
        forecast_set,
        'persistence' as model,
        m.city_code,
        m.issue_date,
        m.target_date,
        m.lead_day,
        t.truth_pm25 as predicted_pm25
    from models as m
    inner join truth as t
        on t.city_code = m.city_code
        and t.local_date = m.issue_date
)

select
    f.forecast_set,
    f.model,
    f.city_code,
    f.issue_date,
    f.target_date,
    f.lead_day,
    case
        when extract(month from f.target_date) in (12, 1, 2) then 'Winter (Dec-Feb)'
        when extract(month from f.target_date) in (3, 4, 5) then 'Spring (Mar-May)'
        when extract(month from f.target_date) in (6, 7, 8, 9) then 'Monsoon (Jun-Sep)'
        else 'Smog season (Oct-Nov)'
    end as season,
    f.predicted_pm25,
    o.truth_pm25 as observed_pm25,
    p.truth_pm25 as persistence_pm25,
    f.predicted_pm25 - o.truth_pm25 as error,
    abs(f.predicted_pm25 - o.truth_pm25) as abs_error
from with_persistence as f
-- only forecasts whose target day has been observed can be scored ...
inner join truth as o
    on o.city_code = f.city_code
    and o.local_date = f.target_date
-- ... and only where persistence exists too, so all models share the same rows
inner join truth as p
    on p.city_code = f.city_code
    and p.local_date = f.issue_date
