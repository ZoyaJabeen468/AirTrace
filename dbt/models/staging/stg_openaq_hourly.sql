select
    sensor_id,
    location_id,
    ts_utc,
    pm2_5 as pm25,
    coverage_pct
from {{ source('silver', 'openaq_hourly') }}
