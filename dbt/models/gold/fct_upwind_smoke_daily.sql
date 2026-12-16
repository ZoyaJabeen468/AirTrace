-- Fix 3 (was Module 6 FE-3 "fire attribution"): upwind smoke risk per city and day.
--
-- What it measures: how much fire smoke COULD be blowing towards the city. Fires detected
-- by satellite in the last 48 h within 300 km, counted when they lie within ±{{ var('upwind_cone_deg') }}° of
-- where the wind came from, weighted by fire power, alignment and distance.
--   smoke_load         sum of those weights
--   smoke_risk_score   0-100: where today's smoke load ranks among ALL city-days (every city,
--                      every year) that had any upwind fire. Relative, not a concentration.
--   smoke_risk_band    None / Low (bottom half) / Elevated / High (top 20 %) / Very high (top 5 %)
-- What it does NOT do: it does not measure smoke in the air or prove that fires caused a
-- city's pollution. Smoke transport, plume height and fires hidden by cloud are not
-- modelled. How much it adds beyond today's pollution is measured in fct_smoke_vs_pm25.
with fires as (
    select
        city_code,
        local_date,
        count(*) as fires_last_48h,
        sum(case when is_upwind then 1 else 0 end) as upwind_fires_48h,
        sum(case when is_upwind then frp_mw else 0 end) as upwind_frp_mw,
        sum(smoke_weight) as smoke_load
    from {{ ref('int_fire_upwind') }}
    group by 1, 2
),

base as (
    select
        d.city_code,
        d.local_date,
        w.wind_from_deg_48h,
        w.wind_speed_48h_ms,
        w.wind_steadiness,
        cast(coalesce(f.fires_last_48h, 0) as {{ dbt.type_int() }}) as fires_last_48h,
        cast(coalesce(f.upwind_fires_48h, 0) as {{ dbt.type_int() }}) as upwind_fires_48h,
        coalesce(f.upwind_frp_mw, 0) as upwind_frp_mw,
        coalesce(f.smoke_load, 0) as smoke_load,
        d.pm25_best_mean,
        n.pm25_best_mean as next_day_pm25_best_mean,
        d.pm25_mean as pm25_cams_mean,
        n.pm25_mean as next_day_pm25_cams_mean
    from {{ ref('fct_city_daily') }} as d
    left join fires as f
        on f.city_code = d.city_code
        and f.local_date = d.local_date
    left join {{ ref('int_city_wind_48h') }} as w
        on w.city_code = d.city_code
        and w.local_date = d.local_date
    left join {{ ref('fct_city_daily') }} as n
        on n.city_code = d.city_code
        and n.local_date = {{ add_days('d.local_date', 1) }}
),

ranked as (
    select
        *,
        percent_rank() over (
            partition by case when smoke_load > 0 then 1 else 0 end
            order by smoke_load
        ) as load_rank
    from base
)

select
    city_code,
    local_date,
    wind_from_deg_48h,
    wind_speed_48h_ms,
    wind_steadiness,
    fires_last_48h,
    upwind_fires_48h,
    upwind_frp_mw,
    smoke_load,
    case when smoke_load > 0 then round(1 + 99 * load_rank, 1) else 0 end as smoke_risk_score,
    case
        when smoke_load = 0 then 'None'
        when load_rank < 0.5 then 'Low'
        when load_rank < 0.8 then 'Elevated'
        when load_rank < 0.95 then 'High'
        else 'Very high'
    end as smoke_risk_band,
    pm25_best_mean,
    next_day_pm25_best_mean,
    next_day_pm25_best_mean - pm25_best_mean as next_day_pm25_best_change,
    pm25_cams_mean,
    next_day_pm25_cams_mean
from ranked
