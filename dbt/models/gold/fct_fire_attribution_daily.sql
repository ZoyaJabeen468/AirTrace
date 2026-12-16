-- DEPRECATED (Fix 3, 16 Dec 2026): use fct_upwind_smoke_daily. Kept so published users
-- don't break; removed after 31 Mar 2027. Same columns and meaning as before: the score is
-- now called smoke_risk_score, "Moderate" is "Elevated" and "Severe" is "Very high".
select
    s.city_code,
    s.local_date,
    s.wind_from_deg_48h,
    s.wind_speed_48h_ms,
    s.wind_steadiness,
    s.fires_last_48h,
    s.upwind_fires_48h,
    s.upwind_frp_mw,
    s.smoke_load,
    s.smoke_risk_score as attribution_score,
    case s.smoke_risk_band
        when 'Elevated' then 'Moderate'
        when 'Very high' then 'Severe'
        else s.smoke_risk_band
    end as attribution_band,
    s.pm25_cams_mean as pm25_mean,
    d.sensor_pm25_mean,
    s.next_day_pm25_cams_mean as next_day_pm25_mean,
    n.sensor_pm25_mean as next_day_sensor_pm25_mean,
    s.next_day_pm25_cams_mean - s.pm25_cams_mean as next_day_pm25_change
from {{ ref('fct_upwind_smoke_daily') }} as s
left join {{ ref('fct_city_daily') }} as d
    on d.city_code = s.city_code
    and d.local_date = s.local_date
left join {{ ref('fct_city_daily') }} as n
    on n.city_code = s.city_code
    and n.local_date = {{ add_days('s.local_date', 1) }}
