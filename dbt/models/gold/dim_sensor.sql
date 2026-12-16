-- Ground sensors with how much hourly data we hold for each, and (Fix 4) the provider's
-- licence. A provider missing from the provider_licence seed is never republished.
with coverage as (
    select
        sensor_id,
        min(ts_utc) as first_hour_utc,
        max(ts_utc) as last_hour_utc,
        count(*) as hours_with_data
    from {{ ref('stg_openaq_hourly') }}
    group by 1
)

select
    s.sensor_id,
    s.location_id,
    s.location_name,
    s.locality,
    s.provider,
    s.is_monitor as is_reference_grade,
    s.lat,
    s.lon,
    s.city_code,
    s.distance_to_city_km,
    c.first_hour_utc,
    c.last_hour_utc,
    coalesce(c.hours_with_data, 0) as hours_with_data,
    coalesce(l.licence, 'not reviewed') as licence,
    l.licence_url,
    coalesce(l.can_republish, false) as can_republish
from {{ ref('stg_openaq_sensors') }} as s
left join coverage as c
    on c.sensor_id = s.sensor_id
left join {{ ref('provider_licence') }} as l
    on l.provider = s.provider
