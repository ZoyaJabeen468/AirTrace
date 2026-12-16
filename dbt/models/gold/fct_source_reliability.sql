-- Module 5 FE-4: a monthly reliability score (0-100) for every source in every city.
--
-- A "source" is one ground sensor, or the CAMS model for that city. Three parts:
--   completeness  share of expected hours that have a reading            (weight 20%)
--   validity      share of readings that passed the stuck/outlier checks (weight 20%)
--   agreement     100 x (1 - normalised mean absolute error vs the truth) (weight 60%)
-- Agreement weighs most: a model is never "missing" an hour, but being always present
-- and often wrong is not reliable.
-- The truth is the reference monitor when the city has one, otherwise the low-cost
-- consensus. A reference monitor is itself checked against the low-cost consensus.
-- Low-cost sensors are scored on their calibrated values (Fix 1): the score says how
-- trustworthy a source is as AirTrace uses it.
-- With fewer than {{ var('min_compared_hours') }} compared hours in a month, agreement (and
-- so the score) is left empty instead of guessing.
with data_end as (
    select max(ts_utc) as last_ts from {{ ref('stg_air_quality_hourly') }}
),

sensor_hours as (
    select
        concat('sensor:', cast(f.sensor_id as {{ dbt.type_string() }})) as source_id,
        case when f.is_reference_grade then 'reference' else 'low_cost' end as source_type,
        f.provider,
        f.sensor_id,
        f.city_code,
        f.ts_utc,
        f.pm25,
        f.is_flagged,
        case
            when f.is_reference_grade
                then case
                    when c.lowcost_sensors >= {{ var('min_lowcost_sensors') }}
                        then c.lowcost_median_pm25
                end
            else c.best_truth_pm25
        end as truth_pm25
    from {{ ref('int_sensor_hourly_calibrated') }} as f
    left join {{ ref('fct_source_comparison_hourly') }} as c
        on c.city_code = f.city_code
        and c.ts_utc = f.ts_utc
    where f.city_code is not null
),

model_hours as (
    select
        concat('model:cams:', a.city_code) as source_id,
        'model' as source_type,
        'Copernicus CAMS (Open-Meteo)' as provider,
        cast(null as {{ dbt.type_bigint() }}) as sensor_id,
        a.city_code,
        a.ts_utc,
        a.pm25,
        coalesce(a.pm25 > {{ var('max_plausible_pm25') }}, false) as is_flagged,
        c.best_truth_pm25 as truth_pm25
    from {{ ref('stg_air_quality_hourly') }} as a
    left join {{ ref('fct_source_comparison_hourly') }} as c
        on c.city_code = a.city_code
        and c.ts_utc = a.ts_utc
    where a.pm25 is not null
),

all_hours as (
    select * from sensor_hours
    union all
    select * from model_hours
),

monthly as (
    select
        source_id,
        source_type,
        provider,
        sensor_id,
        city_code,
        {{ month_start('ts_utc') }} as month,
        min(ts_utc) as first_ts,
        count(*) as hours_reported,
        sum(case when is_flagged then 1 else 0 end) as hours_flagged,
        sum(case when not is_flagged and truth_pm25 is not null then 1 else 0 end)
            as hours_compared,
        sum(case when not is_flagged and truth_pm25 is not null then abs(pm25 - truth_pm25) end)
            as abs_error_sum,
        sum(case when not is_flagged and truth_pm25 is not null then truth_pm25 end) as truth_sum,
        avg(case when not is_flagged and truth_pm25 is not null then pm25 - truth_pm25 end)
            as mean_bias_pm25
    from all_hours
    group by 1, 2, 3, 4, 5, 6
),

expected as (
    -- Hours the source could have reported: from the later of month start / its first
    -- reading, to the earlier of month end / the newest data in the warehouse.
    select
        m.*,
        greatest(
            {{ dbt.datediff(
                "greatest(cast(m.month as " ~ dbt.type_timestamp() ~ "), m.first_ts)",
                "least(cast(" ~ dbt.dateadd('month', 1, 'm.month') ~ " as " ~ dbt.type_timestamp() ~ "), d.last_ts)",
                'hour'
            ) }},
            1
        ) as hours_expected
    from monthly as m
    cross join data_end as d
),

scored as (
    select
        *,
        least(100.0, 100.0 * hours_reported / hours_expected) as completeness_pct,
        100.0 * (hours_reported - hours_flagged) / hours_reported as validity_pct,
        case
            when hours_compared >= {{ var('min_compared_hours') }} and truth_sum > 0
                then greatest(0.0, 100.0 * (1 - abs_error_sum / truth_sum))
        end as agreement_pct
    from expected
)

select
    source_id,
    source_type,
    provider,
    sensor_id,
    city_code,
    month,
    hours_reported,
    hours_expected,
    hours_flagged,
    hours_compared,
    round(completeness_pct, 1) as completeness_pct,
    round(validity_pct, 1) as validity_pct,
    round(agreement_pct, 1) as agreement_pct,
    round(mean_bias_pm25, 1) as mean_bias_pm25,
    round(0.2 * completeness_pct + 0.2 * validity_pct + 0.6 * agreement_pct, 1)
        as reliability_score,
    case
        when agreement_pct is null then 'Not enough data'
        when 0.2 * completeness_pct + 0.2 * validity_pct + 0.6 * agreement_pct >= 80 then 'High'
        when 0.2 * completeness_pct + 0.2 * validity_pct + 0.6 * agreement_pct >= 60 then 'Medium'
        else 'Low'
    end as reliability_band
from scored
