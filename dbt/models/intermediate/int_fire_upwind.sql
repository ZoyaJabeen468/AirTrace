-- Saved as a table: it is reused by several models and tests, and as a view BigQuery
-- re-ran the whole join for each of them (tests timed out after 10 minutes).
{{ config(materialized='table') }}

-- Module 6 FE-2: which fires were UPWIND of each city in the previous 24-48 hours.
--
-- A fire detected on local day F can affect the city on day F (it burned within the last
-- 24 h) and on day F+1 (24-48 h before). For each target day, the fire is upwind when
--   1. the 48 h mean wind comes from the fire's direction, within {{ var('upwind_cone_deg') }}°
--   2. that wind could carry smoke the distance in 48 h (distance <= speed x 48 h)
-- Its contribution ("smoke weight") grows with fire power (FRP) and shrinks with distance
-- and with how far off the wind's axis the fire sits.
-- Low-confidence detections are left out.
with fires as (
    select
        city_code,
        fire_id,
        {{ local_date('acq_ts_utc') }} as fire_date,
        distance_km,
        bearing_deg,
        frp_mw
    from {{ ref('stg_fire_city') }}
    where confidence <> 'low'
),

lags as (
    select 0 as days_before
    union all
    select 1 as days_before
),

paired as (
    select
        f.city_code,
        f.fire_id,
        {{ add_days('f.fire_date', 'l.days_before') }} as local_date,
        l.days_before,
        f.distance_km,
        f.bearing_deg,
        f.frp_mw
    from fires as f
    cross join lags as l
),

with_wind as (
    select
        p.*,
        w.wind_from_deg_48h,
        w.wind_speed_48h_ms,
        {{ angle_diff('w.wind_from_deg_48h', 'p.bearing_deg') }} as off_axis_deg
    from paired as p
    inner join {{ ref('int_city_wind_48h') }} as w
        on w.city_code = p.city_code
        and w.local_date = p.local_date
)

select
    *,
    (
        off_axis_deg <= {{ var('upwind_cone_deg') }}
        and distance_km <= wind_speed_48h_ms * 3.6 * 48
    ) as is_upwind,
    case
        when off_axis_deg <= {{ var('upwind_cone_deg') }}
            and distance_km <= wind_speed_48h_ms * 3.6 * 48
            then coalesce(frp_mw, 0)
            * cos({{ to_rad('off_axis_deg') }})
            * exp(-distance_km / {{ var('smoke_decay_km') }})
        else 0
    end as smoke_weight
from with_wind
