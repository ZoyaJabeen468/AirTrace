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
    coalesce(s.sensors_reporting, 0) as sensors_reporting
from air as a
left join {{ ref('int_fires_city_daily') }} as f
    on f.city_code = a.city_code
    and f.local_date = a.local_date
left join sensors as s
    on s.city_code = a.city_code
    and s.local_date = a.local_date
