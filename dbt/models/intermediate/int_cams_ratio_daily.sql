{{ config(materialized='table') }}
-- Fix 1: how much to scale the CAMS model up (or down) to match the ground, per city and
-- local day. ratio = sum of ground truth ÷ sum of CAMS over matched hours in the last
-- {{ var('cams_ratio_days') }} days (a ratio of sums is steadier than a mean of ratios).
--   city_ratio      from the city's own sensors (needs {{ var('min_compared_hours') }}+ matched hours)
--   national_ratio  from all cities' sensors, for cities without their own
-- Both clamped to [{{ var('cams_ratio_min') }}, {{ var('cams_ratio_max') }}].
-- Tested in docs/CALIBRATION.md part 2 (leave-one-city-out).
with matched as (
    select
        city_code,
        {{ local_date('ts_utc') }} as local_date,
        sum(best_truth_pm25) as truth_sum,
        sum(cams_pm25) as cams_sum,
        count(*) as hours_matched
    from {{ ref('fct_source_comparison_hourly') }}
    where best_truth_pm25 is not null
        and cams_pm25 is not null
    group by 1, 2
),

national as (
    select local_date, sum(truth_sum) as truth_sum, sum(cams_sum) as cams_sum,
        sum(hours_matched) as hours_matched
    from matched
    group by 1
),

city_days as (
    select distinct city_code, local_date from {{ ref('int_city_hourly') }}
),

city_window as (
    select d.city_code, d.local_date, sum(m.truth_sum) as truth_sum, sum(m.cams_sum) as cams_sum,
        sum(m.hours_matched) as hours_matched
    from city_days as d
    inner join matched as m
        on m.city_code = d.city_code
        and m.local_date > {{ add_days('d.local_date', -var('cams_ratio_days')) }}
        and m.local_date <= d.local_date
    group by 1, 2
),

national_window as (
    select d.local_date, sum(n.truth_sum) as truth_sum, sum(n.cams_sum) as cams_sum,
        sum(n.hours_matched) as hours_matched
    from (select distinct local_date from city_days) as d
    inner join national as n
        on n.local_date > {{ add_days('d.local_date', -var('cams_ratio_days')) }}
        and n.local_date <= d.local_date
    group by 1
)

select
    d.city_code,
    d.local_date,
    case
        when c.hours_matched >= {{ var('min_compared_hours') }} and c.cams_sum > 0
            then least(greatest(c.truth_sum / c.cams_sum, {{ var('cams_ratio_min') }}),
                       {{ var('cams_ratio_max') }})
    end as city_ratio,
    coalesce(c.hours_matched, 0) as city_ratio_hours,
    case
        when n.hours_matched >= {{ var('min_compared_hours') }} and n.cams_sum > 0
            then least(greatest(n.truth_sum / n.cams_sum, {{ var('cams_ratio_min') }}),
                       {{ var('cams_ratio_max') }})
    end as national_ratio,
    coalesce(n.hours_matched, 0) as national_ratio_hours
from city_days as d
left join city_window as c
    on c.city_code = d.city_code
    and c.local_date = d.local_date
left join national_window as n
    on n.local_date = d.local_date
