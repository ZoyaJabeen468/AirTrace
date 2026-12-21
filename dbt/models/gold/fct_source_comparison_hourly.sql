-- Module 5 FE-2: the same city and hour as seen by each source.
--   cams_pm25            Copernicus model (Open-Meteo)
--   lowcost_median_pm25  median of the city's low-cost sensors, calibrated (Fix 1),
--                        flagged readings removed; lowcost_median_raw_pm25 before calibration
--   reference_pm25       regulatory-grade monitors (US Embassy / AirNow), when available
-- best_truth_pm25 is what other sources are judged against: the reference monitor when
-- there is one, otherwise the low-cost consensus if at least
-- {{ var('min_lowcost_sensors') }} sensors report in the hour.
with clean as (
    select *
    from {{ ref('int_sensor_hourly_calibrated') }}
    where city_code is not null
        and not is_flagged
),

lowcost as (
    select
        city_code,
        ts_utc,
        {{ median_agg('pm25') }} as lowcost_median_pm25,
        {{ median_agg('pm25_raw') }} as lowcost_median_raw_pm25,
        count(*) as lowcost_sensors,
        -- P0-2: how many of them were corrected by their provider's calibration
        sum(case when calibration = 'calibrated' then 1 else 0 end) as lowcost_calibrated_sensors,
        -- P0-2b: lowest and highest sensor, so 2 disagreeing sensors can be recognised
        min(pm25) as lowcost_min_pm25,
        max(pm25) as lowcost_max_pm25
    from clean
    where not is_reference_grade
    group by 1, 2
),

reference as (
    select
        city_code,
        ts_utc,
        avg(pm25) as reference_pm25,
        count(*) as reference_monitors
    from clean
    where is_reference_grade
    group by 1, 2
),

ground_hours as (
    select city_code, ts_utc from lowcost
    union distinct
    select city_code, ts_utc from reference
)

select
    g.city_code,
    g.ts_utc,
    a.pm25 as cams_pm25,
    l.lowcost_median_pm25,
    l.lowcost_median_raw_pm25,
    coalesce(l.lowcost_sensors, 0) as lowcost_sensors,
    cast(coalesce(l.lowcost_calibrated_sensors, 0) as {{ dbt.type_int() }})
        as lowcost_calibrated_sensors,
    l.lowcost_min_pm25,
    l.lowcost_max_pm25,
    r.reference_pm25,
    coalesce(r.reference_monitors, 0) as reference_monitors,
    l.lowcost_median_pm25 - a.pm25 as lowcost_minus_cams,
    r.reference_pm25 - a.pm25 as reference_minus_cams,
    l.lowcost_median_pm25 - r.reference_pm25 as lowcost_minus_reference,
    coalesce(
        r.reference_pm25,
        case when l.lowcost_sensors >= {{ var('min_lowcost_sensors') }} then l.lowcost_median_pm25 end
    ) as best_truth_pm25,
    case
        when r.reference_pm25 is not null then 'reference'
        when l.lowcost_sensors >= {{ var('min_lowcost_sensors') }} then 'lowcost_consensus'
        else 'none'
    end as truth_source
from ground_hours as g
left join lowcost as l
    on l.city_code = g.city_code
    and l.ts_utc = g.ts_utc
left join reference as r
    on r.city_code = g.city_code
    and r.ts_utc = g.ts_utc
left join {{ ref('stg_air_quality_hourly') }} as a
    on a.city_code = g.city_code
    and a.ts_utc = g.ts_utc
