-- Average of the ground sensors linked to each city, per hour: the "ground truth"
-- that model values and forecasts are checked against.
select
    s.city_code,
    h.ts_utc,
    avg(h.pm25) as sensor_pm25,
    count(*) as sensors_reporting
from {{ ref('stg_openaq_hourly') }} as h
inner join {{ ref('stg_openaq_sensors') }} as s
    on s.sensor_id = h.sensor_id
where s.city_code is not null
group by 1, 2
