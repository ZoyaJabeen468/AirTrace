-- Daily PM2.5 per ground sensor (local day): calibrated values (Fix 1), flagged readings
-- left out. Kept only with at least 18 of 24 hours, so a few hours from a sensor that went
-- offline don't stand for the whole day.
select
    h.sensor_id,
    h.city_code,
    s.is_monitor,
    {{ local_date('h.ts_utc') }} as local_date,
    avg(h.pm25) as pm25_mean,
    max(h.pm25) as pm25_max,
    count(*) as hours_observed
from {{ ref('int_sensor_hourly_calibrated') }} as h
inner join {{ ref('stg_openaq_sensors') }} as s
    on s.sensor_id = h.sensor_id
where not h.is_flagged
group by 1, 2, 3, 4
having count(*) >= 18
