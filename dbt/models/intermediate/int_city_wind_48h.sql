-- Saved as a table: it is reused by several models and tests, and as a view BigQuery
-- re-ran the whole join for each of them (tests timed out after 10 minutes).
{{ config(materialized='table') }}

-- The wind at each city over the 48 hours ending at the end of each local day
-- (that day and the day before): the "transport window" smoke could arrive in.
--
-- Directions can't be averaged directly (the average of 350° and 10° is 0°, not 180°),
-- so each hour becomes a vector (u = east-west, v = north-south), the vectors are
-- averaged, and the mean vector is turned back into a direction.
with hourly as (
    select
        city_code,
        local_date,
        wind_speed_ms,
        -- components of the direction the wind blows TOWARDS
        -wind_speed_ms * sin({{ to_rad('wind_from_deg') }}) as u,
        -wind_speed_ms * cos({{ to_rad('wind_from_deg') }}) as v
    from {{ ref('int_city_hourly') }}
    where wind_speed_ms is not null
        and wind_from_deg is not null
),

daily as (
    select
        city_code,
        local_date,
        sum(u) as u_sum,
        sum(v) as v_sum,
        sum(wind_speed_ms) as speed_sum,
        count(*) as hours
    from hourly
    group by 1, 2
),

two_day as (
    select
        d.city_code,
        d.local_date,
        d.u_sum + coalesce(p.u_sum, 0) as u_sum,
        d.v_sum + coalesce(p.v_sum, 0) as v_sum,
        d.speed_sum + coalesce(p.speed_sum, 0) as speed_sum,
        d.hours + coalesce(p.hours, 0) as hours
    from daily as d
    left join daily as p
        on p.city_code = d.city_code
        and p.local_date = {{ add_days('d.local_date', -1) }}
),

vec as (
    select
        city_code,
        local_date,
        hours,
        u_sum / hours as u_mean,
        v_sum / hours as v_mean,
        speed_sum / hours as mean_speed_ms
    from two_day
),

dir as (
    select
        *,
        sqrt(u_mean * u_mean + v_mean * v_mean) as vector_speed_ms,
        {{ to_deg('atan2(-u_mean, -v_mean)') }} as raw_from_deg
    from vec
)

select
    city_code,
    local_date,
    hours as wind_hours,
    case when raw_from_deg < 0 then raw_from_deg + 360 else raw_from_deg end as wind_from_deg_48h,
    vector_speed_ms as wind_speed_48h_ms,
    mean_speed_ms,
    -- 1 = the wind blew the same way all 48 hours; near 0 = it kept changing direction
    case when mean_speed_ms > 0 then vector_speed_ms / mean_speed_ms end as wind_steadiness
from dir
