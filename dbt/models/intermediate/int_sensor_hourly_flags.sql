-- Module 5 FE-3: every ground-sensor reading, with quality flags.
--
--   is_stuck         the same value for {{ var('stuck_hours') }}+ hours in a row (a frozen sensor)
--   is_implausible   above {{ var('max_plausible_pm25') }} µg/m³ (beyond any real-world reading)
--   is_peer_outlier  far from the other sensors in the same city that hour, measured with
--                    the median and MAD (median absolute deviation), which one bad sensor
--                    can't distort
--
-- Missing hours are measured later as completeness (hours reported / hours expected).
with base as (
    select
        h.sensor_id,
        s.city_code,
        s.is_monitor as is_reference_grade,
        s.provider,
        h.ts_utc,
        h.pm25,
        lag(h.pm25) over (partition by h.sensor_id order by h.ts_utc) as prev_pm25,
        lag(h.ts_utc) over (partition by h.sensor_id order by h.ts_utc) as prev_ts
    from {{ ref('stg_openaq_hourly') }} as h
    inner join {{ ref('stg_openaq_sensors') }} as s
        on s.sensor_id = h.sensor_id
),

-- "Gaps and islands": a new run starts whenever the value changes or an hour is skipped.
runs as (
    select
        *,
        sum(
            case
                when pm25 = prev_pm25 and prev_ts = {{ add_hours('ts_utc', -1) }} then 0
                else 1
            end
        ) over (
            partition by sensor_id order by ts_utc
            rows between unbounded preceding and current row
        ) as run_id
    from base
),

run_lengths as (
    select
        *,
        count(*) over (partition by sensor_id, run_id) as same_value_run_hours
    from runs
),

peers as (
    select
        *,
        {{ median_over('pm25', 'city_code, ts_utc') }} as city_median_pm25,
        count(*) over (partition by city_code, ts_utc) as city_sensors_this_hour
    from run_lengths
),

spread as (
    select
        *,
        {{ median_over('abs(pm25 - city_median_pm25)', 'city_code, ts_utc') }} as city_mad_pm25
    from peers
),

flagged as (
    select
        sensor_id,
        city_code,
        is_reference_grade,
        provider,
        ts_utc,
        pm25,
        same_value_run_hours,
        city_median_pm25,
        city_sensors_this_hour,
        same_value_run_hours >= {{ var('stuck_hours') }} as is_stuck,
        pm25 > {{ var('max_plausible_pm25') }} as is_implausible,
        coalesce(
            city_code is not null
            and city_sensors_this_hour >= 3
            and abs(pm25 - city_median_pm25)
            > greatest({{ var('outlier_mads') }} * 1.4826 * city_mad_pm25, {{ var('outlier_min_gap') }}),
            false
        ) as is_peer_outlier
    from spread
)

select
    *,
    (is_stuck or is_implausible or is_peer_outlier) as is_flagged
from flagged
