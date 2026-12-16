-- Average of the ground sensors linked to each city, per hour: calibrated values (Fix 1),
-- flagged readings (stuck, implausible, outliers) left out.
select
    city_code,
    ts_utc,
    avg(pm25) as sensor_pm25,
    count(*) as sensors_reporting
from {{ ref('int_sensor_hourly_calibrated') }}
where city_code is not null
    and not is_flagged
group by 1, 2
