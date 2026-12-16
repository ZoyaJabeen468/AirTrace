-- One row per city and hour: air quality, weather, and (Fix 1) the best available PM2.5.
--   pm25          the CAMS model (unchanged, complete)
--   pm25_best     the best estimate of what people breathe, from the first available of:
--                   reference      a reference monitor in the city
--                   sensors        the calibrated median of {{ var('min_lowcost_sensors') }}+ low-cost sensors
--                   cams_city      CAMS × the city's own recent ground/CAMS ratio
--                   cams_national  CAMS × the national ratio (cities without sensors)
--                   cams           raw CAMS (no ratio available)
with base as (
    select
        h.*,
        x.best_truth_pm25,
        x.truth_source,
        r.city_ratio,
        r.national_ratio
    from {{ ref('int_city_hourly') }} as h
    left join {{ ref('fct_source_comparison_hourly') }} as x
        on x.city_code = h.city_code
        and x.ts_utc = h.ts_utc
    left join {{ ref('int_cams_ratio_daily') }} as r
        on r.city_code = h.city_code
        and r.local_date = h.local_date
),

best as (
    select
        *,
        case
            when best_truth_pm25 is not null then best_truth_pm25
            when pm25 is not null and city_ratio is not null then pm25 * city_ratio
            when pm25 is not null and national_ratio is not null then pm25 * national_ratio
            else pm25
        end as pm25_best,
        case
            when truth_source = 'reference' then 'reference'
            when best_truth_pm25 is not null then 'sensors'
            when pm25 is not null and city_ratio is not null then 'cams_city'
            when pm25 is not null and national_ratio is not null then 'cams_national'
            when pm25 is not null then 'cams'
        end as pm25_best_source,
        case
            when best_truth_pm25 is null and pm25 is not null
                then coalesce(city_ratio, national_ratio)
        end as cams_adjust_ratio
    from base
)

select
    city_code,
    ts_utc,
    local_date,
    local_hour,
    pm25,
    pm10,
    no2,
    o3,
    so2,
    co,
    aod,
    dust,
    us_aqi,
    is_imputed,
    is_missing,
    temperature_c,
    humidity_pct,
    dew_point_c,
    precipitation_mm,
    pressure_hpa,
    cloud_cover_pct,
    wind_speed_ms,
    wind_from_deg,
    wind_gust_ms,
    boundary_layer_m,
    weather_product,
    {{ pm25_category('pm25') }} as pm25_category,
    pm25_best,
    pm25_best_source,
    cams_adjust_ratio,
    {{ pm25_category('pm25_best') }} as pm25_best_category
from best
