-- Each ground sensor's daily PM2.5 next to the CAMS model value for its city.
-- Module 5 builds its cross-source comparison and reliability score on this table.
select
    s.sensor_id,
    s.city_code,
    s.is_monitor as is_reference_grade,
    s.local_date,
    s.pm25_mean as sensor_pm25_mean,
    s.pm25_max as sensor_pm25_max,
    s.hours_observed,
    c.pm25_mean as cams_pm25_mean,
    s.pm25_mean - c.pm25_mean as sensor_minus_cams
from {{ ref('int_sensor_daily') }} as s
left join {{ ref('fct_city_daily') }} as c
    on c.city_code = s.city_code
    and c.local_date = s.local_date
