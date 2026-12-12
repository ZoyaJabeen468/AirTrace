-- Every stored forecast whose target hour has passed, next to two "truths":
--   * sensor_pm25: average of the city's ground sensors that hour (the real check)
--   * model_pm25:  Open-Meteo's past-hours value. It comes from the same CAMS run as
--     recent forecasts, so at short lead times it is NOT independent truth.
-- Module 7 adds the persistence baseline and the scorecard on top of this table.
select
    f.city_code,
    f.issued_at,
    f.valid_ts,
    f.lead_hours,
    cast(floor((f.lead_hours - 1) / 24) + 1 as {{ dbt.type_int() }}) as lead_day,
    f.pm25 as forecast_pm25,
    s.sensor_pm25,
    s.sensors_reporting,
    f.pm25 - s.sensor_pm25 as error_vs_sensors,
    a.pm25 as model_pm25
from {{ ref('stg_air_quality_forecasts') }} as f
left join {{ ref('int_city_sensor_hourly') }} as s
    on s.city_code = f.city_code
    and s.ts_utc = f.valid_ts
left join {{ ref('stg_air_quality_hourly') }} as a
    on a.city_code = f.city_code
    and a.ts_utc = f.valid_ts
where coalesce(s.sensor_pm25, a.pm25) is not null
