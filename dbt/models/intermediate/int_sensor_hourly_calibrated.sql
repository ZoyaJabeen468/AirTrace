{{ config(materialized='table') }}
-- Fix 1: every ground-sensor reading with its calibrated value.
--   pm25_raw     what the sensor reported
--   pm25         what AirTrace uses: reference monitors as they are; low-cost sensors after
--                their provider's calibration (seed sensor_calibration), which corrects the
--                brand's bias and, where it helped, the effect of humidity
--   calibration  reference | calibrated | raw (no calibration for this provider, or no
--                humidity value for an RH-based one)
with flags as (
    select * from {{ ref('int_sensor_hourly_flags') }}
),

cal as (
    select * from {{ ref('sensor_calibration') }}
),

rh as (
    select city_code, ts_utc, humidity_pct from {{ ref('int_city_hourly') }}
),

joined as (
    select
        f.sensor_id,
        f.city_code,
        f.provider,
        f.is_reference_grade,
        f.ts_utc,
        f.is_flagged,
        f.pm25 as pm25_raw,
        r.humidity_pct,
        c.model,
        c.slope,
        c.rh_coef,
        c.intercept,
        (
            not f.is_reference_grade
            and c.model in ('linear', 'linear_rh')
            and (c.model = 'linear' or r.humidity_pct is not null)
        ) as can_calibrate
    from flags as f
    left join cal as c
        on c.provider = f.provider
    left join rh as r
        on r.city_code = f.city_code
        and r.ts_utc = f.ts_utc
)

select
    sensor_id,
    city_code,
    provider,
    is_reference_grade,
    ts_utc,
    is_flagged,
    pm25_raw,
    case
        when can_calibrate
            then greatest(0, slope * pm25_raw + rh_coef * coalesce(humidity_pct, 0) + intercept)
        else pm25_raw
    end as pm25,
    case
        when is_reference_grade then 'reference'
        when can_calibrate then 'calibrated'
        else 'raw'
    end as calibration
from joined
