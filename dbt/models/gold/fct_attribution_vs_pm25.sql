-- DEPRECATED (Fix 3, 16 Dec 2026): use fct_smoke_vs_pm25 (best-estimate PM2.5, plus the
-- test beyond today's level). Removed after 31 Mar 2027.
-- Module 6 FE-4: does more upwind smoke today mean dirtier air tomorrow?
--
-- One row per city (plus 'ALL') and season. For each we report
--   corr_load_next_pm25    Pearson correlation of ln(1 + smoke_load) with next-day PM2.5
--   corr_load_next_change  ... with the CHANGE in PM2.5 from today to tomorrow, which removes
--                          "it was already polluted" (persistence) from the comparison
--   next_pm25 by band      mean next-day PM2.5 on days with no / low / high upwind smoke
-- The log scale stops a few gigantic fire days from dominating the correlation.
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
        attribution_band,
        next_day_pm25_mean,
        next_day_pm25_change
    from {{ ref('fct_fire_attribution_daily') }}
    where next_day_pm25_mean is not null
),

grouped as (
    select city_code, season, log_load, attribution_band, next_day_pm25_mean, next_day_pm25_change
    from days
    union all
    select 'ALL' as city_code, season, log_load, attribution_band, next_day_pm25_mean, next_day_pm25_change
    from days
    union all
    select city_code, 'All year' as season, log_load, attribution_band, next_day_pm25_mean, next_day_pm25_change
    from days
    union all
    select 'ALL' as city_code, 'All year' as season, log_load, attribution_band, next_day_pm25_mean, next_day_pm25_change
    from days
)

select
    city_code,
    season,
    cast(count(*) as {{ dbt.type_int() }}) as days,
    cast(sum(case when attribution_band <> 'None' then 1 else 0 end) as {{ dbt.type_int() }})
        as days_with_upwind_fire,
    round(corr(log_load, next_day_pm25_mean), 3) as corr_load_next_pm25,
    round(corr(log_load, next_day_pm25_change), 3) as corr_load_next_change,
    round(avg(case when attribution_band = 'None' then next_day_pm25_mean end), 1)
        as next_pm25_no_smoke,
    round(avg(case when attribution_band in ('Low', 'Moderate') then next_day_pm25_mean end), 1)
        as next_pm25_low_moderate,
    round(avg(case when attribution_band in ('High', 'Severe') then next_day_pm25_mean end), 1)
        as next_pm25_high_severe,
    round(avg(case when attribution_band in ('High', 'Severe') then next_day_pm25_change end), 1)
        as next_change_high_severe
from grouped
group by 1, 2
