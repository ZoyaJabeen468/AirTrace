select
    city_code,
    ts_utc,
    pm2_5 as pm25,
    pm10,
    nitrogen_dioxide as no2,
    ozone as o3,
    sulphur_dioxide as so2,
    carbon_monoxide as co,
    aerosol_optical_depth as aod,
    dust,
    us_aqi,
    is_imputed,
    is_missing,
    product as source_product
from {{ source('silver', 'air_quality_hourly') }}
