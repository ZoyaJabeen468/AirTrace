-- The main daily table: one row per city and local day.
with air as (
    select
        city_code,
        local_date,
        avg(pm25) as pm25_mean,
        max(pm25) as pm25_max,
        avg(pm10) as pm10_mean,
        avg(no2) as no2_mean,
        avg(o3) as o3_mean,
        max(us_aqi) as us_aqi_max,
        cast(sum(case when is_imputed then 1 else 0 end) as {{ dbt.type_int() }}) as hours_imputed,
        cast(sum(case when pm25 is not null then 1 else 0 end) as {{ dbt.type_int() }})
            as hours_with_pm25,
        avg(temperature_c) as temperature_mean_c,
        avg(humidity_pct) as humidity_mean_pct,
        sum(precipitation_mm) as precipitation_total_mm,
        avg(wind_speed_ms) as wind_speed_mean_ms,
        avg(boundary_layer_m) as boundary_layer_mean_m
    from {{ ref('int_city_hourly') }}
    group by 1, 2
),

best as (
    select
        city_code,
        local_date,
        avg(pm25_best) as pm25_best_mean,
        max(pm25_best) as pm25_best_max,
        cast(sum(case when pm25_best_source in ('reference', 'sensors', 'sensors_limited')
            then 1 else 0 end) as {{ dbt.type_int() }}) as hours_ground,
        cast(sum(case when pm25_best_source = 'sensors_limited' then 1 else 0 end)
            as {{ dbt.type_int() }}) as hours_sensors_limited,
        cast(sum(case when pm25_provenance = 'calibrated' then 1 else 0 end)
            as {{ dbt.type_int() }}) as hours_calibrated,
        cast(sum(case when pm25_provenance = 'estimated' then 1 else 0 end)
            as {{ dbt.type_int() }}) as hours_estimated,
        cast(sum(case when pm25_best_source = 'reference' then 1 else 0 end)
            as {{ dbt.type_int() }}) as hours_reference,
        cast(sum(case when pm25_best_source = 'cams_city' then 1 else 0 end)
            as {{ dbt.type_int() }}) as hours_cams_city,
        cast(sum(case when pm25_best_source = 'cams_national' then 1 else 0 end)
            as {{ dbt.type_int() }}) as hours_cams_national,
        cast(count(pm25_best) as {{ dbt.type_int() }}) as hours_best,
        -- P0-2b: how well the day's sensor hours are cross-checked (fct_city_hourly.sensor_agreement)
        cast(sum(case when sensor_agreement in ('reference', 'consensus', 'agree') then 1 else 0 end)
            as {{ dbt.type_int() }}) as hours_corroborated,
        cast(sum(case when sensor_agreement = 'single' then 1 else 0 end)
            as {{ dbt.type_int() }}) as hours_single_sensor,
        cast(sum(case when sensor_agreement = 'disagree' then 1 else 0 end)
            as {{ dbt.type_int() }}) as hours_sensors_disagree
    from {{ ref('fct_city_hourly') }}
    group by 1, 2
),

sensors as (
    select
        city_code,
        local_date,
        avg(pm25_mean) as sensor_pm25_mean,
        count(*) as sensors_reporting
    from {{ ref('int_sensor_daily') }}
    where city_code is not null
    group by 1, 2
)

select
    a.city_code,
    a.local_date,
    a.pm25_mean,
    a.pm25_max,
    {{ pm25_category('a.pm25_mean') }} as pm25_category,
    a.pm10_mean,
    a.no2_mean,
    a.o3_mean,
    a.us_aqi_max,
    a.hours_with_pm25,
    a.hours_imputed,
    a.temperature_mean_c,
    a.humidity_mean_pct,
    a.precipitation_total_mm,
    a.wind_speed_mean_ms,
    a.boundary_layer_mean_m,
    coalesce(f.fires_within_50km, 0) as fires_within_50km,
    coalesce(f.fires_within_100km, 0) as fires_within_100km,
    coalesce(f.fires_within_300km, 0) as fires_within_300km,
    coalesce(f.frp_within_100km_mw, 0) as frp_within_100km_mw,
    s.sensor_pm25_mean,
    coalesce(s.sensors_reporting, 0) as sensors_reporting,
    b.pm25_best_mean,
    b.pm25_best_max,
    {{ pm25_category('b.pm25_best_mean') }} as pm25_best_category,
    -- where the day's value mostly came from (see fct_city_hourly.pm25_best_source)
    case
        when b.hours_best = 0 or b.hours_best is null then null
        when b.hours_reference * 2 >= b.hours_best then 'reference'
        when b.hours_ground * 2 >= b.hours_best then 'sensors'
        when b.hours_cams_city * 2 >= b.hours_best then 'cams_city'
        when b.hours_cams_national * 2 >= b.hours_best then 'cams_national'
        when (b.hours_ground + b.hours_cams_city + b.hours_cams_national) * 2 >= b.hours_best
            then 'mixed'
        else 'cams'
    end as pm25_best_source,
    coalesce(b.hours_ground, 0) as hours_ground,
    -- P0-2: what kind of number the day is. "measured"/"calibrated" only when at least 75 %
    -- of the day's hours come from sensors, so one sensor reporting for an hour or two can't
    -- make an estimated day look measured; "mixed" in between; "estimated" with no sensor hour.
    case
        when b.hours_best is null or b.hours_best = 0 then 'unavailable'
        when b.hours_ground * 4 >= b.hours_best * 3
            then case when b.hours_calibrated * 2 >= b.hours_ground then 'calibrated' else 'measured' end
        when b.hours_ground = 0 then 'estimated'
        else 'mixed'
    end as pm25_provenance,
    case when b.hours_best > 0 then b.hours_ground / cast(b.hours_best as {{ dbt.type_float() }}) end
        as sensor_share,
    coalesce(b.hours_sensors_limited, 0) as hours_sensors_limited,
    coalesce(b.hours_calibrated, 0) as hours_calibrated,
    coalesce(b.hours_estimated, 0) as hours_estimated,
    coalesce(b.hours_best, 0) / 24.0 as completeness,
    coalesce(b.hours_corroborated, 0) as hours_corroborated,
    coalesce(b.hours_single_sensor, 0) as hours_single_sensor,
    coalesce(b.hours_sensors_disagree, 0) as hours_sensors_disagree,
    -- P0-2b: can the day's sensor value be trusted on its own?
    --   corroborated      75 %+ of the day's hours cross-checked (monitor, 3+ sensors, 2 agreeing)
    --   sensors_disagree  2 sensors far apart in 25 %+ of the sensor hours
    --   uncorroborated    otherwise (mostly a single sensor, or too few cross-checked hours)
    --   no_sensor         no sensor hour: the value is an estimate (or missing)
    case
        when coalesce(b.hours_ground, 0) = 0 then 'no_sensor'
        when b.hours_sensors_disagree * 4 >= b.hours_ground then 'sensors_disagree'
        when b.hours_corroborated * 4 >= b.hours_best * 3 then 'corroborated'
        else 'uncorroborated'
    end as sensor_check,
    -- the CAMS ratios in force that day (int_cams_ratio_daily), so users of this table can
    -- rebuild the model estimate for any day; both come from 3+-sensor truth only
    r.city_ratio as cams_city_ratio,
    r.national_ratio as cams_national_ratio
from air as a
left join {{ ref('int_fires_city_daily') }} as f
    on f.city_code = a.city_code
    and f.local_date = a.local_date
left join sensors as s
    on s.city_code = a.city_code
    and s.local_date = a.local_date
left join best as b
    on b.city_code = a.city_code
    and b.local_date = a.local_date
left join {{ ref('int_cams_ratio_daily') }} as r
    on r.city_code = a.city_code
    and r.local_date = a.local_date
