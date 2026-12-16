-- Singular test: upwind fires are a subset of all nearby fires, so never more.
select city_code, local_date
from {{ ref('fct_upwind_smoke_daily') }}
where upwind_fires_48h > fires_last_48h
