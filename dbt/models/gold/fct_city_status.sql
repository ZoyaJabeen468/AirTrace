-- P0-2: one row per city: how much of its PM2.5 is measured, how fresh, how complete.
-- Windows end at the newest hour with a value in any city (the data's own end, not the
-- clock), so the table describes the published data even when it is read days later.
{{ config(materialized='table') }}
with data_end as (
    select max(ts_utc) as as_of_utc from {{ ref('fct_city_hourly') }} where pm25_best is not null
),

hourly as (
    select h.*
    from {{ ref('fct_city_hourly') }} as h
    cross join data_end as e
    where h.ts_utc > {{ add_hours('e.as_of_utc', -168) }}
        and h.ts_utc <= e.as_of_utc
),

week as (
    select
        city_code,
        count(pm25_best) as hours_with_value_7d,
        sum(case when pm25_provenance in ('measured', 'calibrated') then 1 else 0 end)
            as hours_sensor_7d,
        sum(case when pm25_provenance = 'calibrated' then 1 else 0 end) as hours_calibrated_7d,
        sum(case when pm25_provenance = 'estimated' then 1 else 0 end) as hours_estimated_7d,
        max(case when pm25_best is not null then ts_utc end) as last_value_utc,
        max(case when pm25_provenance in ('measured', 'calibrated') then ts_utc end)
            as last_sensor_value_utc
    from hourly
    group by 1
),

latest as (
    select h.city_code, h.pm25_provenance as latest_provenance, h.sensors_used as latest_sensors_used
    from {{ ref('fct_city_hourly') }} as h
    inner join week as w
        on w.city_code = h.city_code
        and w.last_value_utc = h.ts_utc
),

readings as (
    select
        r.city_code,
        count(distinct r.sensor_id) as sensors_active_7d,
        count(distinct case
            when r.ts_utc > {{ add_hours('e.as_of_utc', -24) }} and not r.is_flagged then r.sensor_id
        end) as sensors_reporting_24h,
        sum(case when r.ts_utc > {{ add_hours('e.as_of_utc', -24) }} then 1 else 0 end)
            as readings_24h,
        sum(case when r.ts_utc > {{ add_hours('e.as_of_utc', -24) }} and not r.is_flagged
            then 1 else 0 end) as valid_readings_24h,
        count(distinct case when r.calibration = 'calibrated' then r.sensor_id end)
            as sensors_calibrated_7d,
        max(case when not r.is_flagged then r.ts_utc end) as last_sensor_reading_utc
    from {{ ref('int_sensor_hourly_calibrated') }} as r
    cross join data_end as e
    where r.city_code is not null
        and r.ts_utc > {{ add_hours('e.as_of_utc', -168) }}
        and r.ts_utc <= e.as_of_utc
    group by 1
),

linked as (
    select city_code, count(*) as sensors_linked
    from {{ ref('stg_openaq_sensors') }}
    where city_code is not null
    group by 1
)

select
    c.city_code,
    e.as_of_utc,
    cast(coalesce(l.sensors_linked, 0) as {{ dbt.type_int() }}) as sensors_linked,
    cast(coalesce(r.sensors_active_7d, 0) as {{ dbt.type_int() }}) as sensors_active_7d,
    cast(coalesce(r.sensors_reporting_24h, 0) as {{ dbt.type_int() }}) as sensors_reporting_24h,
    cast(coalesce(r.sensors_calibrated_7d, 0) as {{ dbt.type_int() }}) as sensors_calibrated_7d,
    cast(coalesce(r.readings_24h, 0) as {{ dbt.type_int() }}) as readings_24h,
    cast(coalesce(r.valid_readings_24h, 0) as {{ dbt.type_int() }}) as valid_readings_24h,
    r.last_sensor_reading_utc,
    w.last_value_utc,
    w.last_sensor_value_utc,
    t.latest_provenance,
    cast(coalesce(t.latest_sensors_used, 0) as {{ dbt.type_int() }}) as latest_sensors_used,
    cast(coalesce(w.hours_with_value_7d, 0) as {{ dbt.type_int() }}) as hours_with_value_7d,
    case when w.hours_with_value_7d > 0
        then w.hours_sensor_7d / cast(w.hours_with_value_7d as {{ dbt.type_float() }}) end
        as measured_share_7d,
    case when w.hours_with_value_7d > 0
        then w.hours_calibrated_7d / cast(w.hours_with_value_7d as {{ dbt.type_float() }}) end
        as calibrated_share_7d,
    case when w.hours_with_value_7d > 0
        then w.hours_estimated_7d / cast(w.hours_with_value_7d as {{ dbt.type_float() }}) end
        as estimated_share_7d,
    coalesce(w.hours_with_value_7d, 0) / 168.0 as completeness_7d,
    -- the week in one word, same 75 % rule as fct_city_daily.pm25_provenance
    case
        when coalesce(w.hours_with_value_7d, 0) = 0 then 'unavailable'
        when w.hours_sensor_7d * 4 >= w.hours_with_value_7d * 3 then 'sensor'
        when w.hours_sensor_7d = 0 then 'estimated'
        else 'mixed'
    end as coverage_7d
from {{ ref('dim_city') }} as c
cross join data_end as e
left join linked as l on l.city_code = c.city_code
left join readings as r on r.city_code = c.city_code
left join week as w on w.city_code = c.city_code
left join latest as t on t.city_code = c.city_code
