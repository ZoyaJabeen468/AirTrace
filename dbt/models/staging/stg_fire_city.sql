select
    fire_id,
    city_code,
    acq_ts_utc,
    distance_km,
    bearing_deg,
    distance_band,
    frp_mw,
    confidence,
    instrument
from {{ source('silver', 'fire_city') }}
