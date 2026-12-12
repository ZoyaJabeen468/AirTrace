select
    sensor_id,
    location_id,
    location_name,
    locality,
    lat,
    lon,
    provider,
    is_monitor,
    first_seen_utc,
    last_seen_utc,
    city_code,
    distance_to_city_km
from {{ source('silver', 'openaq_sensors') }}
