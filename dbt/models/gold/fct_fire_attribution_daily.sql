-- Module 6 FE-3: a daily smoke attribution score per city.
--
--   smoke_load          sum of the upwind fires' smoke weights (FRP x alignment x distance decay)
--   attribution_score   0-100: where today's smoke load ranks among all city-days that had
--                       any upwind fire (100 = the heaviest upwind smoke on record, 0 = none)
-- next_day_* columns hold the following day's PM2.5 for FE-4.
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
        d.pm25_mean,
        d.sensor_pm25_mean,
        n.pm25_mean as next_day_pm25_mean,
        n.sensor_pm25_mean as next_day_sensor_pm25_mean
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
    case when smoke_load > 0 then round(1 + 99 * load_rank, 1) else 0 end as attribution_score,
    case
        when smoke_load = 0 then 'None'
        when load_rank < 0.5 then 'Low'
        when load_rank < 0.8 then 'Moderate'
        when load_rank < 0.95 then 'High'
        else 'Severe'
    end as attribution_band,
    pm25_mean,
    sensor_pm25_mean,
    next_day_pm25_mean,
    next_day_sensor_pm25_mean,
    next_day_pm25_mean - pm25_mean as next_day_pm25_change
from ranked
