select
    fire_id,
    acq_ts_utc,
    instrument,
    product,
    satellite,
    lat,
    lon,
    frp_mw,
    brightness_k,
    confidence,
    daynight
from {{ source('silver', 'fires') }}
