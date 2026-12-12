select
    city_code,
    ts_utc,
    temperature_2m as temperature_c,
    relative_humidity_2m as humidity_pct,
    dew_point_2m as dew_point_c,
    precipitation as precipitation_mm,
    surface_pressure as pressure_hpa,
    cloud_cover as cloud_cover_pct,
    wind_speed_10m as wind_speed_ms,
    wind_direction_10m as wind_from_deg,
    wind_gusts_10m as wind_gust_ms,
    boundary_layer_height as boundary_layer_m,
    is_imputed as weather_is_imputed,
    is_missing as weather_is_missing,
    product as weather_product
from {{ source('silver', 'weather_hourly') }}
