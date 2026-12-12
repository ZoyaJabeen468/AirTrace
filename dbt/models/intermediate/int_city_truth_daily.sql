-- Module 7: the daily "observed" PM2.5 that forecasts are judged against.
-- The best ground truth from Module 5 (reference monitor, else the median of 3+ low-cost
-- sensors), averaged per local day. A day needs {{ var('min_truth_hours') }}+ hours of it,
-- so a few readings at night can't pass for a whole day.
select
    city_code,
    {{ local_date('ts_utc') }} as local_date,
    avg(best_truth_pm25) as truth_pm25,
    cast(count(*) as {{ dbt.type_int() }}) as truth_hours,
    case
        when sum(case when truth_source = 'reference' then 1 else 0 end) * 2 >= count(*)
            then 'reference'
        else 'lowcost_consensus'
    end as truth_source
from {{ ref('fct_source_comparison_hourly') }}
where best_truth_pm25 is not null
group by 1, 2
having count(*) >= {{ var('min_truth_hours') }}
