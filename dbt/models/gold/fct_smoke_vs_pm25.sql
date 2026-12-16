-- Fix 3: how much does upwind smoke risk tell us about tomorrow's air?
--
-- One row per city (plus 'ALL') and season, using the best-estimate PM2.5 (Fix 1):
--   corr_load_next_pm25         correlation of ln(1 + smoke_load) with next-day PM2.5
--   corr_load_next_change       ... with the change from today to tomorrow
--   corr_load_beyond_today      ... with what today's PM2.5 does NOT explain: the residual
--                               of next-day PM2.5 after a straight-line fit on today's
--                               (per group). The honest test: it removes "it was already
--                               polluted" and the shared winter season.
--   next_pm25_* by band         mean next-day PM2.5 on days with no / low-elevated /
--                               high-very high upwind smoke
-- Correlation is not causation: fire season is also winter, with stagnant air.
with days as (
    select
        city_code,
        case
            when extract(month from local_date) in (10, 11) then 'Oct-Nov (rice stubble)'
            when extract(month from local_date) in (4, 5) then 'Apr-May (wheat residue)'
            else 'Rest of year'
        end as season,
        ln(1 + smoke_load) as log_load,
        smoke_risk_band as band,
        pm25_best_mean as today_pm25,
        next_day_pm25_best_mean as next_pm25,
        next_day_pm25_best_change as next_change
    from {{ ref('fct_upwind_smoke_daily') }}
    where next_day_pm25_best_mean is not null
        and pm25_best_mean is not null
),

grouped as (
    select city_code, season, log_load, band, today_pm25, next_pm25, next_change from days
    union all
    select 'ALL', season, log_load, band, today_pm25, next_pm25, next_change from days
    union all
    select city_code, 'All year', log_load, band, today_pm25, next_pm25, next_change from days
    union all
    select 'ALL', 'All year', log_load, band, today_pm25, next_pm25, next_change from days
),

fit as (  -- next_pm25 ~ a + b * today_pm25, per group (covariance form works on BigQuery too)
    select
        city_code,
        season,
        covar_samp(today_pm25, next_pm25) / nullif(var_samp(today_pm25), 0) as b,
        avg(next_pm25) as mean_next,
        avg(today_pm25) as mean_today
    from grouped
    group by 1, 2
),

resid as (
    select
        g.*,
        g.next_pm25 - (f.mean_next + f.b * (g.today_pm25 - f.mean_today)) as beyond_today
    from grouped as g
    inner join fit as f
        on f.city_code = g.city_code
        and f.season = g.season
)

select
    city_code,
    season,
    cast(count(*) as {{ dbt.type_int() }}) as days,
    cast(sum(case when band <> 'None' then 1 else 0 end) as {{ dbt.type_int() }})
        as days_with_upwind_fire,
    round(corr(log_load, next_pm25), 3) as corr_load_next_pm25,
    round(corr(log_load, next_change), 3) as corr_load_next_change,
    round(corr(log_load, beyond_today), 3) as corr_load_beyond_today,
    round(avg(case when band = 'None' then next_pm25 end), 1) as next_pm25_no_smoke,
    round(avg(case when band in ('Low', 'Elevated') then next_pm25 end), 1)
        as next_pm25_low_elevated,
    round(avg(case when band in ('High', 'Very high') then next_pm25 end), 1)
        as next_pm25_high_very_high,
    round(avg(case when band in ('High', 'Very high') then next_change end), 1)
        as next_change_high_very_high
from resid
group by 1, 2
