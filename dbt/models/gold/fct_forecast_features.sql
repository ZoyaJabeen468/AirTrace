-- Module 7: one row per city and local day with everything known by the END of that day,
-- for the forecasting models (Python adds the lags: yesterday, last 7 days, ...).
-- truth_pm25 is the ground-truth daily mean (empty on days without enough sensor data).
select
    d.city_code,
    d.local_date,
    t.truth_pm25,
    t.truth_hours,
    t.truth_source,
    d.pm25_mean as cams_pm25,
    d.hours_with_pm25 as cams_hours,
    d.pm10_mean as cams_pm10,
    d.temperature_mean_c,
    d.humidity_mean_pct,
    d.precipitation_total_mm,
    d.wind_speed_mean_ms,
    d.boundary_layer_mean_m,
    a.wind_from_deg_48h,
    a.wind_speed_48h_ms,
    a.smoke_load,
    a.attribution_score,
    d.fires_within_100km,
    c.lat,
    c.lon
from {{ ref('fct_city_daily') }} as d
inner join {{ ref('dim_city') }} as c
    on c.city_code = d.city_code
left join {{ ref('int_city_truth_daily') }} as t
    on t.city_code = d.city_code
    and t.local_date = d.local_date
left join {{ ref('fct_fire_attribution_daily') }} as a
    on a.city_code = d.city_code
    and a.local_date = d.local_date
