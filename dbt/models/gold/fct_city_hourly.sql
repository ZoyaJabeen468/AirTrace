-- One row per city and hour: air quality, weather, and (Fix 1) the best available PM2.5.
--   pm25          the CAMS model (unchanged, complete)
--   pm25_best     the best estimate of what people breathe, from the first available of:
--                   reference        a reference monitor in the city
--                   sensors          the calibrated median of {{ var('min_lowcost_sensors') }}+ low-cost sensors
--                   sensors_limited  P0-2: the median of the 1-2 sensors that reported (a
--                                    leave-one-out test, docs/DATA_QUALITY.md, found even one
--                                    calibrated sensor about half as wrong as the estimates below)
--                   cams_city        CAMS × the city's own recent ground/CAMS ratio
--                   cams_national  CAMS × the national ratio (cities without sensors)
--                   cams           raw CAMS (no ratio available)
--   pm25_provenance  P0-2, what kind of number pm25_best is:
--                   measured     sensor readings used as reported (no calibration applied)
--                   calibrated   sensor readings, at least one corrected by its provider's
--                                calibration (low-cost sensors: NOT reference-grade)
--                   estimated    the CAMS model, adjusted or not (no sensor that hour)
--                   unavailable  no value at all
--   sensors_used / sensors_calibrated  how many sensors are behind a sensor-based value
--   sensor_agreement  P0-2b, how well a sensor-based value is cross-checked:
--                   reference   an official monitor
--                   consensus   3+ sensors (the median; one bad sensor can't move it)
--                   agree       2 sensors within {{ var('pair_disagree_ratio') }}x / {{ var('pair_disagree_gap') }} µg/m³ of each other
--                   disagree    2 sensors further apart: the value is their mean, but which
--                               one is right is unknown
--                   single      1 sensor, nothing to compare it with
--                   none        no sensor (an estimate) or no value
-- best_truth_pm25 (3+ sensors) is unchanged: forecasts, CAMS ratios and reliability scores
-- are still judged against the consensus only.
with base as (
    select
        h.*,
        x.best_truth_pm25,
        x.truth_source,
        x.lowcost_median_pm25,
        x.lowcost_min_pm25,
        x.lowcost_max_pm25,
        coalesce(x.lowcost_sensors, 0) as lowcost_sensors,
        coalesce(x.lowcost_calibrated_sensors, 0) as lowcost_calibrated_sensors,
        coalesce(x.reference_monitors, 0) as reference_monitors,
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
            when lowcost_sensors > 0 then lowcost_median_pm25
            when pm25 is not null and city_ratio is not null then pm25 * city_ratio
            when pm25 is not null and national_ratio is not null then pm25 * national_ratio
            else pm25
        end as pm25_best,
        case
            when truth_source = 'reference' then 'reference'
            when best_truth_pm25 is not null then 'sensors'
            when lowcost_sensors > 0 then 'sensors_limited'
            when pm25 is not null and city_ratio is not null then 'cams_city'
            when pm25 is not null and national_ratio is not null then 'cams_national'
            when pm25 is not null then 'cams'
        end as pm25_best_source,
        case
            when best_truth_pm25 is null and lowcost_sensors = 0 and pm25 is not null
                then coalesce(city_ratio, national_ratio)
        end as cams_adjust_ratio
    from base
),

labelled as (
    select
        *,
        case
            when pm25_best_source = 'reference' then reference_monitors
            when pm25_best_source in ('sensors', 'sensors_limited') then lowcost_sensors
            else 0
        end as sensors_used,
        case
            when pm25_best_source in ('sensors', 'sensors_limited') then lowcost_calibrated_sensors
            else 0
        end as sensors_calibrated,
        case
            when pm25_best is null then 'unavailable'
            when pm25_best_source = 'reference' then 'measured'
            when pm25_best_source in ('sensors', 'sensors_limited')
                then case when lowcost_calibrated_sensors > 0 then 'calibrated' else 'measured' end
            else 'estimated'
        end as pm25_provenance,
        case
            when pm25_best_source = 'reference' then 'reference'
            when pm25_best_source = 'sensors' then 'consensus'
            when pm25_best_source = 'sensors_limited' and lowcost_sensors = 1 then 'single'
            when pm25_best_source = 'sensors_limited'
                and lowcost_max_pm25 > {{ var('pair_disagree_ratio') }} * lowcost_min_pm25
                and lowcost_max_pm25 - lowcost_min_pm25 > {{ var('pair_disagree_gap') }}
                then 'disagree'
            when pm25_best_source = 'sensors_limited' then 'agree'
            else 'none'
        end as sensor_agreement
    from best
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
    {{ pm25_category('pm25_best') }} as pm25_best_category,
    pm25_provenance,
    cast(sensors_used as {{ dbt.type_int() }}) as sensors_used,
    cast(sensors_calibrated as {{ dbt.type_int() }}) as sensors_calibrated,
    sensor_agreement
from labelled
