-- Module 7 FE-1/FE-3: the stored CAMS forecasts as daily means, so they can be scored
-- exactly like our own model. For each city and local issue day, the LATEST forecast
-- issued that day is used (it's what a reader would have seen that evening), and its
-- hours are averaged per target day. lead_day 1 = tomorrow, 2 = the day after.
with issues as (
    select
        city_code,
        issued_at,
        {{ local_date('issued_at') }} as issue_date,
        dense_rank() over (
            partition by city_code, {{ local_date('issued_at') }} order by issued_at desc
        ) as issue_rank
    from {{ ref('stg_air_quality_forecasts') }}
    group by 1, 2
),

hourly as (
    select
        f.city_code,
        i.issue_date,
        {{ local_date('f.valid_ts') }} as target_date,
        f.pm25
    from {{ ref('stg_air_quality_forecasts') }} as f
    inner join issues as i
        on i.city_code = f.city_code
        and i.issued_at = f.issued_at
        and i.issue_rank = 1
)

select
    city_code,
    issue_date,
    target_date,
    cast({{ dbt.datediff('issue_date', 'target_date', 'day') }} as {{ dbt.type_int() }}) as lead_day,
    avg(pm25) as predicted_pm25
from hourly
group by 1, 2, 3
having count(pm25) >= 18
    and {{ dbt.datediff('issue_date', 'target_date', 'day') }} between 1 and 2
