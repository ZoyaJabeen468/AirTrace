-- Fires near each city per local day, counted inside three distance rings.
-- Rings are cumulative: a fire 30 km away counts in the 50, 100 and 300 km totals.
select
    city_code,
    {{ local_date('acq_ts_utc') }} as local_date,
    cast(sum(case when distance_km <= 50 then 1 else 0 end) as {{ dbt.type_int() }}) as fires_within_50km,
    cast(sum(case when distance_km <= 100 then 1 else 0 end) as {{ dbt.type_int() }}) as fires_within_100km,
    cast(count(*) as {{ dbt.type_int() }}) as fires_within_300km,
    sum(case when distance_km <= 100 then frp_mw else 0 end) as frp_within_100km_mw,
    cast(sum(case when distance_km <= 100 and confidence = 'high' then 1 else 0 end)
        as {{ dbt.type_int() }}) as high_confidence_fires_within_100km
from {{ ref('stg_fire_city') }}
group by 1, 2
