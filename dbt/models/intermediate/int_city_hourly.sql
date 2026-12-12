-- One row per city and hour: air quality and weather side by side.
select
    aq.city_code,
    aq.ts_utc,
    {{ local_date('aq.ts_utc') }} as local_date,
    {{ local_hour('aq.ts_utc') }} as local_hour,
    aq.pm25,
    aq.pm10,
    aq.no2,
    aq.o3,
    aq.so2,
    aq.co,
    aq.aod,
    aq.dust,
    aq.us_aqi,
    aq.is_imputed,
    aq.is_missing,
    w.temperature_c,
    w.humidity_pct,
    w.dew_point_c,
    w.precipitation_mm,
    w.pressure_hpa,
    w.cloud_cover_pct,
    w.wind_speed_ms,
    w.wind_from_deg,
    w.wind_gust_ms,
    w.boundary_layer_m,
    w.weather_product
from {{ ref('stg_air_quality_hourly') }} as aq
left join {{ ref('stg_weather_hourly') }} as w
    on w.city_code = aq.city_code
    and w.ts_utc = aq.ts_utc
