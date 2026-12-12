select
    city_code,
    issued_at,
    valid_ts,
    lead_hours,
    pm2_5 as pm25,
    pm10,
    us_aqi
from {{ source('silver', 'air_quality_forecasts') }}
